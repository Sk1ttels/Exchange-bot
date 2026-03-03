"""Main entry point — wires all handlers and starts the bot."""
import asyncio
import logging

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters,
)

import database as db
from config import BOT_TOKEN
from states import (
    ADMIN_ADD_EMP_WAIT_ID,
    ADMIN_ADD_EMP_WAIT_NAME,
    ADMIN_CREATE_TEAM_NAME,
    ADMIN_ASSIGN_PICK_EMP,
    ADMIN_ASSIGN_PICK_TEAM,
    ADMIN_REMOVE_PICK_EMP,
    ADMIN_REMOVE_PICK_TEAM,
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
    REPORT_PICK_TYPE,
    REPORT_PICK_PERIOD,
    REPORT_CUSTOM_FROM,
    REPORT_CUSTOM_TO,
)

from handlers.common import cmd_start, cmd_help, cancel_handler
from handlers.admin import (
    admin_panel,
    back_to_main,
    admin_add_emp_start,
    admin_add_emp_id,
    admin_add_emp_name,
    admin_list_employees,
    admin_create_team_start,
    admin_create_team_name,
    admin_list_teams,
    admin_assign_start,
    admin_assign_pick_emp,
    admin_assign_pick_team,
    admin_remove_start,
    admin_remove_pick_emp,
    admin_remove_pick_team,
)
from handlers.orders import (
    new_order_start,
    order_pick_team,
    order_pick_direction,
    order_fiat_currency,
    order_fiat_amount,
    order_crypto_currency,
    order_client_info,
    order_confirm,
    my_orders,
    complete_order_start,
    complete_pick_order,
    complete_crypto_amount,
    complete_profit,
    complete_notes,
)
from handlers.reports import (
    report_start,
    report_pick_type,
    report_pick_team,
    report_pick_period,
    report_custom_from,
    report_custom_to,
)

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def build_application() -> Application:
    app = Application.builder().token(BOT_TOKEN).build()

    # ── BASIC COMMANDS ──────────────────────────────────────────────────────
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(MessageHandler(filters.Regex("^🔙 Головне меню$"), back_to_main))
    app.add_handler(MessageHandler(filters.Regex("^⚙️ Адмін панель$"), admin_panel))
    app.add_handler(MessageHandler(filters.Regex("^👥 Список співробітників$"), admin_list_employees))
    app.add_handler(MessageHandler(filters.Regex("^📋 Список команд$"), admin_list_teams))
    app.add_handler(MessageHandler(filters.Regex("^📋 Мої заявки$"), my_orders))

    # ── ADD EMPLOYEE CONVERSATION ───────────────────────────────────────────
    app.add_handler(ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^👤 Додати співробітника$"), admin_add_emp_start),
        ],
        states={
            ADMIN_ADD_EMP_WAIT_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_add_emp_id)],
            ADMIN_ADD_EMP_WAIT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_add_emp_name)],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_handler, pattern="^cancel$"),
            CommandHandler("cancel", cancel_handler),
        ],
        per_message=False,
    ))

    # ── CREATE TEAM CONVERSATION ────────────────────────────────────────────
    app.add_handler(ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^🏷 Створити команду$"), admin_create_team_start),
        ],
        states={
            ADMIN_CREATE_TEAM_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_create_team_name)],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_handler, pattern="^cancel$"),
            CommandHandler("cancel", cancel_handler),
        ],
        per_message=False,
    ))

    # ── ASSIGN EMPLOYEE TO TEAM CONVERSATION ───────────────────────────────
    app.add_handler(ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^🔗 Призначити в команду$"), admin_assign_start),
        ],
        states={
            ADMIN_ASSIGN_PICK_EMP: [CallbackQueryHandler(admin_assign_pick_emp, pattern=r"^asgn_emp_\d+$")],
            ADMIN_ASSIGN_PICK_TEAM: [CallbackQueryHandler(admin_assign_pick_team, pattern=r"^asgn_team_\d+$")],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_handler, pattern="^cancel$"),
            CommandHandler("cancel", cancel_handler),
        ],
        per_message=False,
    ))

    # ── REMOVE EMPLOYEE FROM TEAM CONVERSATION ─────────────────────────────
    app.add_handler(ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^❌ Видалити з команди$"), admin_remove_start),
        ],
        states={
            ADMIN_REMOVE_PICK_EMP: [CallbackQueryHandler(admin_remove_pick_emp, pattern=r"^rem_emp_\d+$")],
            ADMIN_REMOVE_PICK_TEAM: [CallbackQueryHandler(admin_remove_pick_team, pattern=r"^rem_team_\d+$")],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_handler, pattern="^cancel$"),
            CommandHandler("cancel", cancel_handler),
        ],
        per_message=False,
    ))

    # ── NEW ORDER CONVERSATION ──────────────────────────────────────────────
    app.add_handler(ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^➕ Нова заявка$"), new_order_start),
        ],
        states={
            ORDER_PICK_TEAM: [CallbackQueryHandler(order_pick_team, pattern=r"^oteam_\d+$")],
            ORDER_PICK_DIRECTION: [CallbackQueryHandler(order_pick_direction, pattern=r"^dir_(buy|sell)$")],
            ORDER_FIAT_CURRENCY: [CallbackQueryHandler(order_fiat_currency, pattern=r"^fiat_\w+$")],
            ORDER_FIAT_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, order_fiat_amount)],
            ORDER_CRYPTO_CURRENCY: [CallbackQueryHandler(order_crypto_currency, pattern=r"^crypto_\w+$")],
            ORDER_CLIENT_INFO: [MessageHandler(filters.TEXT & ~filters.COMMAND, order_client_info)],
            ORDER_CONFIRM: [CallbackQueryHandler(order_confirm, pattern=r"^confirm_yes$")],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_handler, pattern="^cancel$"),
            CommandHandler("cancel", cancel_handler),
        ],
        per_message=False,
    ))

    # ── COMPLETE ORDER CONVERSATION ─────────────────────────────────────────
    app.add_handler(ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^✅ Закрити заявку$"), complete_order_start),
        ],
        states={
            COMPLETE_PICK_ORDER: [CallbackQueryHandler(complete_pick_order, pattern=r"^order_\d+$")],
            COMPLETE_CRYPTO_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, complete_crypto_amount)],
            COMPLETE_PROFIT: [MessageHandler(filters.TEXT & ~filters.COMMAND, complete_profit)],
            COMPLETE_NOTES: [MessageHandler(filters.TEXT & ~filters.COMMAND, complete_notes)],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_handler, pattern="^cancel$"),
            CommandHandler("cancel", cancel_handler),
        ],
        per_message=False,
    ))

    # ── REPORT CONVERSATION ─────────────────────────────────────────────────
    app.add_handler(ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^📊 Звіт$"), report_start),
        ],
        states={
            REPORT_PICK_TYPE: [
                CallbackQueryHandler(report_pick_type, pattern=r"^rtype_(me|team|all)$"),
            ],
            REPORT_PICK_PERIOD: [
                CallbackQueryHandler(report_pick_team, pattern=r"^rteam_\d+$"),
                CallbackQueryHandler(report_pick_period, pattern=r"^period_(today|week|month|all|custom)$"),
            ],
            REPORT_CUSTOM_FROM: [MessageHandler(filters.TEXT & ~filters.COMMAND, report_custom_from)],
            REPORT_CUSTOM_TO: [MessageHandler(filters.TEXT & ~filters.COMMAND, report_custom_to)],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_handler, pattern="^cancel$"),
            CommandHandler("cancel", cancel_handler),
        ],
        per_message=False,
    ))

    return app


async def main():
    await db.init_db()
    logger.info("Database initialized.")

    app = build_application()
    logger.info("Bot starting...")
    await app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    asyncio.run(main())
