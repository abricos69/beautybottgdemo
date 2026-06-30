"""Клієнти бота."""
import aiosqlite

from .base import get_db


async def get_user(user_id: int) -> aiosqlite.Row | None:
    db = await get_db()
    async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cur:
        return await cur.fetchone()


async def get_all_user_ids() -> list[int]:
    db = await get_db()
    async with db.execute("SELECT user_id FROM users") as cur:
        return [row["user_id"] for row in await cur.fetchall()]


async def upsert_user(user_id: int, name: str, phone: str) -> None:
    db = await get_db()
    await db.execute(
        "INSERT INTO users(user_id, name, phone) VALUES (?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET name = excluded.name, phone = excluded.phone",
        (user_id, name, phone),
    )
    await db.commit()
