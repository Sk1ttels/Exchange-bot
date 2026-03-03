"""Admin panel: manage employees and teams."""
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

import database as db
from keyboards import (
    admin_menu_keyboard,
    main_menu_keyboard,
    employees_keyboard,
    teams_keyboard,
)
from states import (
    ADMIN_ADD_EMP_WAIT_ID,
    ADMIN_ADD_EMP_WAIT_NAME,
    ADMIN_CREATE_TEAM_NAME,
    ADMIN_ASSIGN_PICK_EMP,
    ADMIN_ASSIGN_PICK_TEAM,
    ADMIN_REMOVE_PICK_EMP,
    ADMIN_REMOVE_PICK_TEAM,
)
from handlers.common import require_admin, cancel_handler


# ── ADMIN MENU ─────────────────────────────────────────────────────────────

async def admin_panel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    emp = await require_admin(update)
    if not emp:
        return
    await update.message.reply_text(
        "⚙️ <b>Адмін панель</b>\n\nОберіть дію:",
        parse_mode="HTML",
        reply_markup=admin_menu_keyboard(),
    )


async def back_to_main(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    emp = await db.get_employee(user.id)
    is_admin = bool(emp.get("is_admin")) if emp else False
    await update.message.reply_text(
        "🏠 Головне меню",
        reply_markup=main_menu_keyboard(is_admin),
    )


# ── ADD EMPLOYEE ───────────────────────────────────────────────────────────

async def admin_add_emp_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    emp = await require_admin(update)
    if not emp:
        return ConversationHandler.END
    await update.message.reply_text(
        "👤 <b>Додати співробітника</b>\n\n"
        "Введіть Telegram ID нового співробітника.\n"
        "<i>Щоб дізнатись ID, попросіть надіслати /start боту @userinfobot</i>",
        parse_mode="HTML",
    )
    return ADMIN_ADD_EMP_WAIT_ID


async def admin_add_emp_id(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if not text.lstrip("-").isdigit():
        await update.message.reply_text("⚠️ Введіть коректний числовий ID.")
        return ADMIN_ADD_EMP_WAIT_ID

    ctx.user_data["new_emp_tg_id"] = int(text)
    await update.message.reply_text("✏️ Тепер введіть ім'я та прізвище співробітника:")
    return ADMIN_ADD_EMP_WAIT_NAME


async def admin_add_emp_name(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    full_name = update.message.text.strip()
    tg_id = ctx.user_data.pop("new_emp_tg_id", None)
    if not tg_id:
        await update.message.reply_text("❌ Помилка. Почніть знову.")
        return ConversationHandler.END

    await db.add_employee(tg_id, "", full_name)
    await update.message.reply_text(
        f"✅ Співробітника <b>{full_name}</b> (ID: <code>{tg_id}</code>) додано!",
        parse_mode="HTML",
        reply_markup=admin_menu_keyboard(),
    )
    return ConversationHandler.END


# ── LIST EMPLOYEES ─────────────────────────────────────────────────────────

async def admin_list_employees(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    emp = await require_admin(update)
    if not emp:
        return

    employees = await db.list_employees()
    if not employees:
        await update.message.reply_text("👥 Жодного співробітника ще не додано.")
        return

    lines = ["👥 <b>Список співробітників:</b>\n"]
    for i, e in enumerate(employees, 1):
        uname = f"@{e['username']}" if e.get("username") else "—"
        role = "👑 Адмін" if e["is_admin"] else "💼 Співробітник"
        lines.append(
            f"{i}. <b>{e['full_name']}</b>\n"
            f"   ID: <code>{e['telegram_id']}</code> | {uname} | {role}"
        )
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


# ── CREATE TEAM ────────────────────────────────────────────────────────────

async def admin_create_team_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    emp = await require_admin(update)
    if not emp:
        return ConversationHandler.END
    await update.message.reply_text("🏷 <b>Нова команда</b>\n\nВведіть назву команди:", parse_mode="HTML")
    ctx.user_data["admin_emp_id"] = emp["id"]
    return ADMIN_CREATE_TEAM_NAME


async def admin_create_team_name(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    name = update.message.text.strip()
    emp_id = ctx.user_data.pop("admin_emp_id", None)
    team_id = await db.create_team(name, emp_id)
    await update.message.reply_text(
        f"✅ Команду <b>{name}</b> (#{team_id}) створено!",
        parse_mode="HTML",
        reply_markup=admin_menu_keyboard(),
    )
    return ConversationHandler.END


# ── LIST TEAMS ─────────────────────────────────────────────────────────────

async def admin_list_teams(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    emp = await require_admin(update)
    if not emp:
        return

    teams = await db.list_teams()
    if not teams:
        await update.message.reply_text("🏷 Жодної команди ще не створено.")
        return

    lines = ["🏷 <b>Список команд:</b>\n"]
    for t in teams:
        members = await db.get_team_employees(t["id"])
        names = ", ".join(m["full_name"] for m in members) or "—"
        lines.append(f"• <b>{t['name']}</b> (#{t['id']})\n  Члени: {names}")

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


# ── ASSIGN EMPLOYEE TO TEAM ────────────────────────────────────────────────

async def admin_assign_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    emp = await require_admin(update)
    if not emp:
        return ConversationHandler.END

    employees = await db.list_employees()
    if not employees:
        await update.message.reply_text("⚠️ Немає співробітників.")
        return ConversationHandler.END

    await update.message.reply_text(
        "🔗 <b>Призначити в команду</b>\n\nОберіть співробітника:",
        parse_mode="HTML",
        reply_markup=employees_keyboard(employees, prefix="asgn_emp"),
    )
    return ADMIN_ASSIGN_PICK_EMP


async def admin_assign_pick_emp(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    emp_id = int(query.data.split("_")[2])
    ctx.user_data["assign_emp_id"] = emp_id

    teams = await db.list_teams()
    if not teams:
        await query.edit_message_text("⚠️ Жодної команди не знайдено.")
        return ConversationHandler.END

    await query.edit_message_text(
        "Оберіть команду:",
        reply_markup=teams_keyboard(teams, prefix="asgn_team"),
    )
    return ADMIN_ASSIGN_PICK_TEAM


async def admin_assign_pick_team(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    team_id = int(query.data.split("_")[2])
    emp_id = ctx.user_data.pop("assign_emp_id", None)

    await db.assign_employee_to_team(emp_id, team_id)

    emp = await db.get_employee_by_id(emp_id)
    team = await db.get_team(team_id)
    await query.edit_message_text(
        f"✅ <b>{emp['full_name']}</b> призначено в команду <b>{team['name']}</b>!",
        parse_mode="HTML",
    )
    return ConversationHandler.END


# ── REMOVE EMPLOYEE FROM TEAM ──────────────────────────────────────────────

async def admin_remove_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    emp = await require_admin(update)
    if not emp:
        return ConversationHandler.END

    employees = await db.list_employees()
    if not employees:
        await update.message.reply_text("⚠️ Немає співробітників.")
        return ConversationHandler.END

    await update.message.reply_text(
        "❌ <b>Видалити з команди</b>\n\nОберіть співробітника:",
        parse_mode="HTML",
        reply_markup=employees_keyboard(employees, prefix="rem_emp"),
    )
    return ADMIN_REMOVE_PICK_EMP


async def admin_remove_pick_emp(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    emp_id = int(query.data.split("_")[2])
    ctx.user_data["remove_emp_id"] = emp_id

    teams = await db.get_employee_teams(emp_id)
    if not teams:
        await query.edit_message_text("⚠️ Цей співробітник не належить жодній команді.")
        return ConversationHandler.END

    await query.edit_message_text(
        "Оберіть команду, з якої видалити:",
        reply_markup=teams_keyboard(teams, prefix="rem_team"),
    )
    return ADMIN_REMOVE_PICK_TEAM


async def admin_remove_pick_team(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    team_id = int(query.data.split("_")[2])
    emp_id = ctx.user_data.pop("remove_emp_id", None)

    await db.remove_employee_from_team(emp_id, team_id)

    emp = await db.get_employee_by_id(emp_id)
    team = await db.get_team(team_id)
    await query.edit_message_text(
        f"✅ <b>{emp['full_name']}</b> видалено з команди <b>{team['name']}</b>.",
        parse_mode="HTML",
    )
    return ConversationHandler.END
