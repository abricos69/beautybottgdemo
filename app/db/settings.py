"""Налаштування (key/value) та перемикач сповіщень."""
from .base import get_db


async def ensure_setting(key: str, value: str) -> None:
    db = await get_db()
    await db.execute(
        "INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)", (key, value)
    )


async def get_setting(key: str, default: str = "") -> str:
    db = await get_db()
    async with db.execute("SELECT value FROM settings WHERE key = ?", (key,)) as cur:
        row = await cur.fetchone()
        return row["value"] if row else default


async def set_setting(key: str, value: str) -> None:
    db = await get_db()
    await db.execute(
        "INSERT INTO settings(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
    await db.commit()


async def is_admin_notify_on() -> bool:
    return (await get_setting("admin_notify", "1")) == "1"
