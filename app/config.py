"""Завантаження конфігурації з .env."""
import os
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

ADMIN_IDS = [
    int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x
]

TIMEZONE = os.getenv("TIMEZONE", "Europe/Kyiv")
TZ = ZoneInfo(TIMEZONE)

CURRENCY = os.getenv("CURRENCY", "грн")

# Значення за замовчуванням для сповіщень адміну.
# Реальний стан зберігається в БД (settings.admin_notify) і перемикається в адмінці.
ADMIN_NOTIFY_DEFAULT = os.getenv("ADMIN_NOTIFY", "true").lower() in ("1", "true", "yes")

DB_PATH = os.getenv("DB_PATH", "salon.db")

BOOKING_DAYS_AHEAD = int(os.getenv("BOOKING_DAYS_AHEAD", "14"))

# Графік роботи за замовчуванням (можна змінити в адмінці).
DEFAULT_WORK_START = "09:00"
DEFAULT_WORK_END = "20:00"
DEFAULT_SLOT_MINUTES = 60


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS
