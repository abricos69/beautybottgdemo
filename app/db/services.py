"""Послуги салону."""
import aiosqlite

from .base import get_db


async def get_services(only_active: bool = True) -> list[aiosqlite.Row]:
    db = await get_db()
    q = "SELECT * FROM services"
    if only_active:
        q += " WHERE active = 1"
    q += " ORDER BY category, name"
    async with db.execute(q) as cur:
        return await cur.fetchall()


async def get_service(service_id: int) -> aiosqlite.Row | None:
    db = await get_db()
    async with db.execute("SELECT * FROM services WHERE id = ?", (service_id,)) as cur:
        return await cur.fetchone()


async def add_service(
    name: str, price: int, duration: int, category: str = "", description: str = ""
) -> int:
    db = await get_db()
    cur = await db.execute(
        "INSERT INTO services(name, price, duration, category, description) "
        "VALUES (?, ?, ?, ?, ?)",
        (name, price, duration, category, description),
    )
    await db.commit()
    return cur.lastrowid


async def update_service_field(service_id: int, field: str, value) -> None:
    if field not in ("name", "price", "duration", "category", "description"):
        raise ValueError(f"Неприпустиме поле: {field}")
    db = await get_db()
    await db.execute(
        f"UPDATE services SET {field} = ? WHERE id = ?", (value, service_id)
    )
    await db.commit()


async def delete_service(service_id: int) -> None:
    db = await get_db()
    await db.execute("UPDATE services SET active = 0 WHERE id = ?", (service_id,))
    await db.commit()
