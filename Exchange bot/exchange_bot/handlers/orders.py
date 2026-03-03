"""Order creation and completion conversation handlers."""
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

import database as db
from keyboards import (
    teams_keyboard,
    direction_keyboard,
    fiat_currency_keyboard,
    crypto_currency_keyboard,
    orders_keyboard,
    confirm_keyboard,
    main_menu_keyboard,
)
from states import (
    ORDER_PICK_TEAM,
    ORDER_PICK_DIRECTION,
    ORDER_FIAT_CURRENCY,
    ORDER_FIAT_AMOUNT,
    ORDER_CRYPTO_CURRENCY,
    ORDER_CLIENT_INFO,
    ORDER_CONFIRM,
    COMPLETE_PICK_ORDER,
    COMPLETE_CRYPTO_AMOUNT,
    COMPLETE_PROFIT,
    COMPLETE_NOTES,
)
from handlers.common import require_employee


def _order_summary(data: dict) -> str:
    direction_label = "💵 Фіат → Крипто" if data.get("direction") == "buy" else "🪙 Крипто → Фіат"
    return (
        f"📋 <b>Нова заявка</b>\n\n"
        f"Команда: <b>{data.get('team_name', '—')}</b>\n"
        f"Тип: {direction_label}\n"
        f"Фіат: <b>{data.get('fiat_amount')} {data.get('fiat_currency')}</b>\n"
        f"Крипто: <b>{data.get('crypto_currency')}</b>\n"
        f"Клієнт: {data.get('client_info') or '—'}"
    )


# ── NEW ORDER ──────────────────────────────────────────────────────────────

async def new_order_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    emp = await require_employee(update)
    if not emp:
        return ConversationHandler.END

    teams = await db.get_employee_teams(emp["id"])
    if not teams:
        await update.message.reply_text(
            "⚠️ Вас ще не призначено жодній команді.\n"
            "Зверніться до адміністратора."
        )
        return ConversationHandler.END

    ctx.user_data["order"] = {"employee_id": emp["id"]}
    await update.message.reply_text(
        "➕ <b>Нова заявка</b>\n\nОберіть команду:",
        parse_mode="HTML",
        reply_markup=teams_keyboard(teams, prefix="oteam"),
    )
    return ORDER_PICK_TEAM


async def order_pick_team(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, team_id_str = query.data.rsplit("_", 1)
    team_id = int(team_id_str)
    team = await db.get_team(team_id)

    ctx.user_data["order"]["team_id"] = team_id
    ctx.user_data["order"]["team_name"] = team["name"]

    await query.edit_message_text(
        "Оберіть тип операції:",
        reply_markup=direction_keyboard(),
    )
    return ORDER_PICK_DIRECTION


async def order_pick_direction(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    direction = "buy" if query.data == "dir_buy" else "sell"
    ctx.user_data["order"]["direction"] = direction

    await query.edit_message_text(
        "Оберіть фіатну валюту:",
        reply_markup=fiat_currency_keyboard(),
    )
    return ORDER_FIAT_CURRENCY


async def order_fiat_currency(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    currency = query.data.split("_", 1)[1]
    ctx.user_data["order"]["fiat_currency"] = currency

    await query.edit_message_text(f"Введіть суму у <b>{currency}</b>:", parse_mode="HTML")
    return ORDER_FIAT_AMOUNT


async def order_fiat_amount(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip().replace(",", ".")
    try:
        amount = float(text)
        if amount <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Введіть коректне позитивне число.")
        return ORDER_FIAT_AMOUNT

    ctx.user_data["order"]["fiat_amount"] = amount
    await update.message.reply_text(
        "Оберіть криптовалюту:",
        reply_markup=crypto_currency_keyboard(),
    )
    return ORDER_CRYPTO_CURRENCY


async def order_crypto_currency(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    currency = query.data.split("_", 1)[1]
    ctx.user_data["order"]["crypto_currency"] = currency

    await query.edit_message_text(
        "Введіть інформацію про клієнта (ім'я, нікнейм, гаманець):\n"
        "<i>Або надішліть — щоб пропустити</i>",
        parse_mode="HTML",
    )
    return ORDER_CLIENT_INFO


async def order_client_info(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    ctx.user_data["order"]["client_info"] = "" if text == "—" else text

    summary = _order_summary(ctx.user_data["order"])
    await update.message.reply_text(
        summary + "\n\n<b>Підтвердити?</b>",
        parse_mode="HTML",
        reply_markup=confirm_keyboard(),
    )
    return ORDER_CONFIRM


async def order_confirm(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = ctx.user_data.pop("order", {})
    order_id = await db.create_order(
        employee_id=data["employee_id"],
        team_id=data["team_id"],
        direction=data["direction"],
        fiat_currency=data["fiat_currency"],
        fiat_amount=data["fiat_amount"],
        crypto_currency=data["crypto_currency"],
        client_info=data.get("client_info", ""),
    )

    direction_label = "💵 Фіат → Крипто" if data["direction"] == "buy" else "🪙 Крипто → Фіат"
    await query.edit_message_text(
        f"✅ <b>Заявку #{order_id} створено!</b>\n\n"
        f"Команда: {data['team_name']}\n"
        f"Тип: {direction_label}\n"
        f"Сума: {data['fiat_amount']} {data['fiat_currency']} → {data['crypto_currency']}\n\n"
        f"Коли клієнт надішле кошти — закрийте заявку через «✅ Закрити заявку».",
        parse_mode="HTML",
    )
    return ConversationHandler.END


# ── VIEW MY ORDERS ─────────────────────────────────────────────────────────

async def my_orders(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    emp = await require_employee(update)
    if not emp:
        return

    orders = await db.get_employee_orders(emp["id"], status="pending")
    if not orders:
        await update.message.reply_text("📋 У вас немає активних заявок.")
        return

    lines = [f"📋 <b>Ваші активні заявки ({len(orders)}):</b>\n"]
    for o in orders:
        direction_label = "💵→🪙" if o["direction"] == "buy" else "🪙→💵"
        client = o.get("client_info") or "—"
        lines.append(
            f"<b>#{o['id']}</b> {direction_label} | {o['fiat_amount']} {o['fiat_currency']} → {o['crypto_currency']}\n"
            f"  Клієнт: {client} | {o['created_at'][:16]}"
        )

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


# ── COMPLETE ORDER ─────────────────────────────────────────────────────────

async def complete_order_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    emp = await require_employee(update)
    if not emp:
        return ConversationHandler.END

    orders = await db.get_employee_orders(emp["id"], status="pending")
    if not orders:
        await update.message.reply_text("✅ У вас немає активних заявок для закриття.")
        return ConversationHandler.END

    await update.message.reply_text(
        "✅ <b>Закрити заявку</b>\n\nОберіть заявку:",
        parse_mode="HTML",
        reply_markup=orders_keyboard(orders),
    )
    ctx.user_data["complete"] = {"employee_id": emp["id"]}
    return COMPLETE_PICK_ORDER


async def complete_pick_order(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    order_id = int(query.data.split("_")[1])
    order = await db.get_order(order_id)

    ctx.user_data["complete"]["order_id"] = order_id
    ctx.user_data["complete"]["order"] = order

    direction_label = "💵 Фіат → Крипто" if order["direction"] == "buy" else "🪙 Крипто → Фіат"
    await query.edit_message_text(
        f"📋 <b>Заявка #{order_id}</b>\n"
        f"Тип: {direction_label}\n"
        f"Сума фіат: {order['fiat_amount']} {order['fiat_currency']}\n"
        f"Крипто: {order['crypto_currency']}\n\n"
        f"Введіть кількість крипти, яку ви відправили клієнту\n"
        f"<i>(наприклад: 100.5)</i>",
        parse_mode="HTML",
    )
    return COMPLETE_CRYPTO_AMOUNT


async def complete_crypto_amount(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip().replace(",", ".")
    try:
        amount = float(text)
        if amount <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Введіть коректне позитивне число.")
        return COMPLETE_CRYPTO_AMOUNT

    ctx.user_data["complete"]["crypto_amount"] = amount
    order = ctx.user_data["complete"]["order"]
    await update.message.reply_text(
        f"Введіть <b>профіт в UAH</b> по цій угоді:\n"
        f"<i>Отримано: {order['fiat_amount']} {order['fiat_currency']}\n"
        f"Відправлено: {amount} {order['crypto_currency']}</i>",
        parse_mode="HTML",
    )
    return COMPLETE_PROFIT


async def complete_profit(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip().replace(",", ".")
    try:
        profit = float(text)
    except ValueError:
        await update.message.reply_text("⚠️ Введіть коректне число (можна від'ємне).")
        return COMPLETE_PROFIT

    ctx.user_data["complete"]["profit"] = profit
    await update.message.reply_text(
        "Додайте нотатки до угоди (або надішліть — щоб пропустити):"
    )
    return COMPLETE_NOTES


async def complete_notes(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    notes = "" if text == "—" else text
    data = ctx.user_data.pop("complete", {})

    await db.complete_order(
        order_id=data["order_id"],
        crypto_amount=data["crypto_amount"],
        profit_uah=data["profit"],
        notes=notes,
    )

    order = data["order"]
    emp = await db.get_employee(update.effective_user.id)
    is_admin = bool(emp.get("is_admin")) if emp else False

    await update.message.reply_text(
        f"✅ <b>Заявку #{data['order_id']} закрито!</b>\n\n"
        f"Крипто відправлено: <b>{data['crypto_amount']} {order['crypto_currency']}</b>\n"
        f"Профіт: <b>{data['profit']:+.2f} UAH</b>\n"
        f"Нотатки: {notes or '—'}",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(is_admin),
    )
    return ConversationHandler.END
