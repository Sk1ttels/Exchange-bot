import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "8785500252:AAFc7sx5gIy2CCF1KxqDPiV5TKFCaoOc2Zc")

# Telegram IDs of admins (comma-separated in env, e.g. "123456789,987654321")
_admin_env = os.getenv("ADMIN_IDS", "5554286686")
ADMIN_IDS: list[int] = [int(x) for x in _admin_env.split(",") if x.strip().isdigit()]

DATABASE_PATH = os.getenv("DATABASE_PATH", "exchange_bot.db")

FIAT_CURRENCIES = ["UAH", "USD", "EUR", "GBP", "RUB", "PLN"]
CRYPTO_CURRENCIES = ["USDT", "BTC", "ETH", "BNB", "TRX", "TON", "USDC"]
