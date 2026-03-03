from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from config import FIAT_CURRENCIES, CRYPTO_CURRENCIES


def main_menu_keyboard(is_admin: bool = False) -> ReplyKeyboardMarkup:
    buttons = [
        ["➕ Нова заявка", "📋 Мої заявки"],
        ["✅ Закрити заявку", "📊 Звіт"],
    ]
    if is_admin:
        buttons.append(["⚙️ Адмін панель"])
    return ReplyKeyboardMarkup(buttons, resize_keyboard=True)


def admin_menu_keyboard() -> ReplyKeyboardMarkup:
    buttons = [
        ["👤 Додати співробітника", "👥 Список співробітників"],
        ["🏷 Створити команду", "📋 Список команд"],
        ["🔗 Призначити в команду", "❌ Видалити з команди"],
        ["🔙 Головне меню"],
    ]
    return ReplyKeyboardMarkup(buttons, resize_keyboard=True)


def fiat_currency_keyboard() -> InlineKeyboardMarkup:
    rows = []
    row = []
    for i, cur in enumerate(FIAT_CURRENCIES):
        row.append(InlineKeyboardButton(cur, callback_data=f"fiat_{cur}"))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton("❌ Скасувати", callback_data="cancel")])
    return InlineKeyboardMarkup(rows)


def crypto_currency_keyboard() -> InlineKeyboardMarkup:
    rows = []
    row = []
    for i, cur in enumerate(CRYPTO_CURRENCIES):
        row.append(InlineKeyboardButton(cur, callback_data=f"crypto_{cur}"))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton("❌ Скасувати", callback_data="cancel")])
    return InlineKeyboardMarkup(rows)


def direction_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("💵 Фіат → Крипто (купівля)", callback_data="dir_buy"),
            InlineKeyboardButton("🪙 Крипто → Фіат (продаж)", callback_data="dir_sell"),
        ],
        [InlineKeyboardButton("❌ Скасувати", callback_data="cancel")],
    ])


def teams_keyboard(teams: list[dict], prefix: str = "team") -> InlineKeyboardMarkup:
    rows = []
    for t in teams:
        rows.append([InlineKeyboardButton(t["name"], callback_data=f"{prefix}_{t['id']}")])
    rows.append([InlineKeyboardButton("❌ Скасувати", callback_data="cancel")])
    return InlineKeyboardMarkup(rows)


def employees_keyboard(employees: list[dict], prefix: str = "emp") -> InlineKeyboardMarkup:
    rows = []
    for e in employees:
        label = e["full_name"]
        if e.get("username"):
            label += f" (@{e['username']})"
        rows.append([InlineKeyboardButton(label, callback_data=f"{prefix}_{e['id']}")])
    rows.append([InlineKeyboardButton("❌ Скасувати", callback_data="cancel")])
    return InlineKeyboardMarkup(rows)


def orders_keyboard(orders: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for o in orders:
        label = (
            f"#{o['id']} | {o['fiat_amount']} {o['fiat_currency']} → "
            f"{o['crypto_currency']} | {o['created_at'][:10]}"
        )
        rows.append([InlineKeyboardButton(label, callback_data=f"order_{o['id']}")])
    rows.append([InlineKeyboardButton("❌ Скасувати", callback_data="cancel")])
    return InlineKeyboardMarkup(rows)


def confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Підтвердити", callback_data="confirm_yes"),
            InlineKeyboardButton("❌ Скасувати", callback_data="cancel"),
        ]
    ])


def report_period_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Сьогодні", callback_data="period_today")],
        [InlineKeyboardButton("📅 Цей тиждень", callback_data="period_week")],
        [InlineKeyboardButton("📅 Цей місяць", callback_data="period_month")],
        [InlineKeyboardButton("📅 Весь час", callback_data="period_all")],
        [InlineKeyboardButton("📅 Власний діапазон", callback_data="period_custom")],
        [InlineKeyboardButton("❌ Скасувати", callback_data="cancel")],
    ])


def report_type_keyboard(is_admin: bool) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton("👤 Мій звіт", callback_data="rtype_me")],
        [InlineKeyboardButton("🏷 По команді", callback_data="rtype_team")],
    ]
    if is_admin:
        rows.append([InlineKeyboardButton("📊 Загальний звіт (всі)", callback_data="rtype_all")])
    rows.append([InlineKeyboardButton("❌ Скасувати", callback_data="cancel")])
    return InlineKeyboardMarkup(rows)
