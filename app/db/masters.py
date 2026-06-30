"""Майстри та їхні послуги."""
import aiosqlite

from .base import get_db
from .schedule import ensure_master_schedule


async def get_masters(only_active: bool = True) -> list[aiosqlite.Row]:
    db = await get_db()
    q = "SELECT * FROM masters"
    if only_active:
        q += " WHERE active = 1"
    q += " ORDER BY name"
    async with db.execute(q) as cur:
        return await cur.fetchall()


async def get_master(master_id: int) -> aiosqlite.Row | None:
    db = await get_db()
    async with db.execute("SELECT * FROM masters WHERE id = ?", (master_id,)) as cur:
        return await cur.fetchone()


async def add_master(name: str) -> int:
    db = await get_db()
    cur = await db.execute("INSERT INTO masters(name) VALUES (?)", (name,))
    await db.commit()
    master_id = cur.lastrowid
    await ensure_master_schedule(master_id)
    return master_id


async def delete_master(master_id: int) -> None:
    """Деактивуємо майстра, щоб не втрачати історію записів."""
    db = await get_db()
    await db.execute("UPDATE masters SET active = 0 WHERE id = ?", (master_id,))
    await db.commit()


# ----------------------------------------------------- майстер <-> послуга ----
async def get_master_services(master_id: int, only_active: bool = True) -> list[aiosqlite.Row]:
    db = await get_db()
    q = (
        "SELECT s.* FROM services s "
        "JOIN master_services ms ON ms.service_id = s.id "
        "WHERE ms.master_id = ?"
    )
    if only_active:
        q += " AND s.active = 1"
    q += " ORDER BY s.category, s.name"
    async with db.execute(q, (master_id,)) as cur:
        return await cur.fetchall()


async def master_has_service(master_id: int, service_id: int) -> bool:
    db = await get_db()
    async with db.execute(
        "SELECT 1 FROM master_services WHERE master_id = ? AND service_id = ?",
        (master_id, service_id),
    ) as cur:
        return await cur.fetchone() is not None


async def link_service(master_id: int, service_id: int) -> None:
    db = await get_db()
    await db.execute(
        "INSERT OR IGNORE INTO master_services(master_id, service_id) VALUES (?, ?)",
        (master_id, service_id),
    )
    await db.commit()


async def unlink_service(master_id: int, service_id: int) -> None:
    db = await get_db()
    await db.execute(
        "DELETE FROM master_services WHERE master_id = ? AND service_id = ?",
        (master_id, service_id),
    )
    await db.commit()
