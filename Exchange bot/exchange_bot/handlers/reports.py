"""Report generation handlers."""
from datetime import date, timedelta
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

import database as db
from keyboards import (
    report_type_keyboard,
    report_period_keyboard,
    teams_keyboard,
    main_menu_keyboard,
)
from states import (
    REPORT_PICK_TYPE,
    REPORT_PICK_PERIOD,
    REPORT_CUSTOM_FROM,
    REPORT_CUSTOM_TO,
)
from handlers.common import require_employee


def _period_dates(period: str) -> tuple[str, str]:
    today = date.today()
    if period == "today":
        return today.isoformat(), today.isoformat()
    elif period == "week":
        start = today - timedelta(days=today.weekday())
        return start.isoformat(), today.isoformat()
    elif period == "month":
        start = today.replace(day=1)
        return start.isoformat(), today.isoformat()
    else:  # all
        return "", ""


async def report_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    emp = await require_employee(update)
    if not emp:
        return ConversationHandler.END

    ctx.user_data["report"] = {"employee_id": emp["id"], "is_admin": bool(emp.get("is_admin"))}
    await update.message.reply_text(
        "📊 <b>Звіт</b>\n\nОберіть тип звіту:",
        parse_mode="HTML",
        reply_markup=report_type_keyboard(bool(emp.get("is_admin"))),
    )
    return REPORT_PICK_TYPE


async def report_pick_type(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    rtype = query.data.split("_", 1)[1]  # me / team / all
    ctx.user_data["report"]["type"] = rtype

    if rtype == "team":
        emp_id = ctx.user_data["report"]["employee_id"]
        is_admin = ctx.user_data["report"]["is_admin"]
        if is_admin:
            teams = await db.list_teams()
        else:
            teams = await db.get_employee_teams(emp_id)

        if not teams:
            await query.edit_message_text("⚠️ Немає доступних команд.")
            return ConversationHandler.END

        await query.edit_message_text(
            "Оберіть команду:",
            reply_markup=teams_keyboard(teams, prefix="rteam"),
        )
        return REPORT_PICK_PERIOD  # We handle team selection via a different callback

    await query.edit_message_text(
        "Оберіть період:",
        reply_markup=report_period_keyboard(),
    )
    return REPORT_PICK_PERIOD


async def report_pick_team(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Called when user taps a team button while report type is 'team'."""
    query = update.callback_query
    await query.answer()
    team_id = int(query.data.split("_")[1])
    ctx.user_data["report"]["team_id"] = team_id

    await query.edit_message_text(
        "Оберіть період:",
        reply_markup=report_period_keyboard(),
    )
    return REPORT_PICK_PERIOD


async def report_pick_period(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    period_key = query.data.split("_", 1)[1]  # today / week / month / all / custom

    if period_key == "custom":
        await query.edit_message_text(
            "Введіть початкову дату (формат РРРР-ММ-ДД):\n<i>Наприклад: 2024-01-01</i>",
            parse_mode="HTML",
        )
        return REPORT_CUSTOM_FROM

    date_from, date_to = _period_dates(period_key)
    await _send_report(query, ctx.user_data["report"], date_from, date_to)
    ctx.user_data.pop("report", None)
    return ConversationHandler.END


async def report_custom_from(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    try:
        date.fromisoformat(text)
    except ValueError:
        await update.message.reply_text("⚠️ Невірний формат. Введіть РРРР-ММ-ДД:")
        return REPORT_CUSTOM_FROM

    ctx.user_data["report"]["date_from"] = text
    await update.message.reply_text("Введіть кінцеву дату (РРРР-ММ-ДД):")
    return REPORT_CUSTOM_TO


async def report_custom_to(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    try:
        date.fromisoformat(text)
    except ValueError:
        await update.message.reply_text("⚠️ Невірний формат. Введіть РРРР-ММ-ДД:")
        return REPORT_CUSTOM_TO

    data = ctx.user_data.pop("report", {})
    await _send_report_msg(update, data, data.get("date_from", ""), text)
    return ConversationHandler.END


async def _send_report(query, report_data: dict, date_from: str, date_to: str):
    """Send report via callback query message edit."""
    text = await _build_report_text(report_data, date_from, date_to)
    await query.edit_message_text(text, parse_mode="HTML")


async def _send_report_msg(update: Update, report_data: dict, date_from: str, date_to: str):
    """Send report via new message."""
    text = await _build_report_text(report_data, date_from, date_to)
    emp = await db.get_employee(update.effective_user.id)
    is_admin = bool(emp.get("is_admin")) if emp else False
    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(is_admin),
    )


async def _build_report_text(report_data: dict, date_from: str, date_to: str) -> str:
    rtype = report_data.get("type")
    period_label = f"{date_from} — {date_to}" if date_from else "Весь час"

    if rtype == "me":
        emp_id = report_data["employee_id"]
        emp = await db.get_employee_by_id(emp_id)
        stats = await db.get_stats_for_employee(emp_id, date_from, date_to)
        orders = await db.get_employee_orders(emp_id)
        completed = [o for o in orders if o["status"] == "completed"]
        pending_count = sum(1 for o in orders if o["status"] == "pending")

        # Filter by date if needed
        if date_from:
            completed = [o for o in completed if o["created_at"][:10] >= date_from]
        if date_to:
            completed = [o for o in completed if o["created_at"][:10] <= date_to]

        lines = [
            f"📊 <b>Звіт: {emp['full_name']}</b>",
            f"📅 Період: {period_label}\n",
            f"✅ Угод завершено: <b>{stats['count']}</b>",
            f"⏳ Активних заявок: <b>{pending_count}</b>",
            f"💰 Загальний профіт: <b>{stats['profit']:+.2f} UAH</b>",
        ]

        if completed:
            lines.append("\n<b>Останні 5 угод:</b>")
            for o in completed[:5]:
                lines.append(
                    f"  #{o['id']} | {o['fiat_amount']} {o['fiat_currency']} → "
                    f"{o.get('crypto_amount', '?')} {o['crypto_currency']} | "
                    f"Профіт: {(o.get('profit_uah') or 0):+.2f} UAH"
                )
        return "\n".join(lines)

    elif rtype == "team":
        team_id = report_data.get("team_id")
        team = await db.get_team(team_id)
        stats = await db.get_stats_for_team(team_id, date_from, date_to)
        members = await db.get_team_employees(team_id)

        lines = [
            f"📊 <b>Звіт команди: {team['name']}</b>",
            f"📅 Період: {period_label}\n",
            f"✅ Угод завершено: <b>{stats['count']}</b>",
            f"💰 Загальний профіт: <b>{stats['profit']:+.2f} UAH</b>",
            "\n<b>По співробітниках:</b>",
        ]

        for m in members:
            mstats = await db.get_stats_for_employee(m["id"], date_from, date_to)
            lines.append(
                f"  👤 {m['full_name']}: {mstats['count']} угод | {mstats['profit']:+.2f} UAH"
            )

        return "\n".join(lines)

    elif rtype == "all":
        rows = await db.get_full_report(date_from, date_to)
        total_deals = sum(r["deals"] for r in rows)
        total_profit = sum(r["profit"] for r in rows)

        lines = [
            "📊 <b>Загальний звіт</b>",
            f"📅 Період: {period_label}\n",
            f"✅ Всього угод: <b>{total_deals}</b>",
            f"💰 Загальний профіт: <b>{total_profit:+.2f} UAH</b>",
            "\n<b>По співробітниках:</b>",
        ]
        for r in rows:
            uname = f" (@{r['username']})" if r.get("username") else ""
            lines.append(
                f"  👤 {r['full_name']}{uname}: {r['deals']} угод | {r['profit']:+.2f} UAH"
            )
        return "\n".join(lines)

    return "⚠️ Невідомий тип звіту."
