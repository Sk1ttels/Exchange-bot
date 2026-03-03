"""Common handlers: /start, /help, auth helpers."""
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

import database as db
from config import ADMIN_IDS
from keyboards import main_menu_keyboard


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    employee = await db.get_employee(user.id)

    if not employee:
        # Auto-register if they're in ADMIN_IDS
        if user.id in ADMIN_IDS:
            await db.add_employee(user.id, user.username or "", user.full_name, is_admin=1)
            employee = await db.get_employee(user.id)
        else:
            await update.message.reply_text(
                "👋 Вітаємо!\n\nВи ще не зареєстровані в системі. "
                "Зверніться до адміністратора для реєстрації."
            )
            return

    is_admin = bool(employee.get("is_admin"))
    await update.message.reply_text(
        f"👋 Вітаємо, <b>{employee['full_name']}</b>!\n"
        f"{'🔑 Ви адміністратор системи.' if is_admin else '💼 Ви зареєстровані як співробітник.'}\n\n"
        "Оберіть дію в меню нижче:",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(is_admin),
    )


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 <b>Допомога</b>\n\n"
        "➕ <b>Нова заявка</b> — створити нову угоду обміну\n"
        "📋 <b>Мої заявки</b> — переглянути активні заявки\n"
        "✅ <b>Закрити заявку</b> — завершити угоду і зафіксувати профіт\n"
        "📊 <b>Звіт</b> — переглянути статистику і профіт\n\n"
        "<b>Адміністратор:</b>\n"
        "⚙️ <b>Адмін панель</b> — керування співробітниками та командами",
        parse_mode="HTML",
    )


async def cancel_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Universal cancel for ConversationHandlers."""
    ctx.user_data.clear()
    user = update.effective_user
    emp = await db.get_employee(user.id)
    is_admin = bool(emp.get("is_admin")) if emp else False

    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text("❌ Скасовано.")
    else:
        await update.message.reply_text(
            "❌ Дію скасовано.",
            reply_markup=main_menu_keyboard(is_admin),
        )
    return ConversationHandler.END


async def require_employee(update: Update) -> dict | None:
    """Return employee dict or send error and return None."""
    user = update.effective_user
    emp = await db.get_employee(user.id)
    if not emp:
        text = "⛔ Ви не зареєстровані. Зверніться до адміністратора."
        if update.message:
            await update.message.reply_text(text)
        elif update.callback_query:
            await update.callback_query.answer(text, show_alert=True)
    return emp


async def require_admin(update: Update) -> dict | None:
    """Return employee dict if admin, else send error."""
    emp = await require_employee(update)
    if emp and not emp.get("is_admin"):
        text = "⛔ Ця команда доступна лише адміністраторам."
        if update.message:
            await update.message.reply_text(text)
        elif update.callback_query:
            await update.callback_query.answer(text, show_alert=True)
        return None
    return emp
