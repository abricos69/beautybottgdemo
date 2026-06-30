"""Індивідуальний графік роботи майстрів (по днях тижня)."""
import aiosqlite

from app.config import DEFAULT_WORK_START, DEFAULT_WORK_END
from .base import get_db
from .settings import get_setting


async def ensure_master_schedule(master_id: int) -> None:
    """Створює 7 рядків графіка за замовчуванням (усі дні робочі, типові години)."""
    db = await get_db()
    ws = await get_setting("work_start", DEFAULT_WORK_START)
    we = await get_setting("work_end", DEFAULT_WORK_END)
    for weekday in range(7):
        await db.execute(
            "INSERT OR IGNORE INTO master_schedule(master_id, weekday, is_working, "
            "work_start, work_end) VALUES (?, ?, 1, ?, ?)",
            (master_id, weekday, ws, we),
        )
    await db.commit()


async def backfill_schedules() -> None:
    """Гарантує графік для всіх наявних майстрів (міграція старих БД)."""
    db = await get_db()
    async with db.execute("SELECT id FROM masters") as cur:
        ids = [row["id"] for row in await cur.fetchall()]
    for mid in ids:
        await ensure_master_schedule(mid)


async def get_master_schedule(master_id: int) -> list[aiosqlite.Row]:
    db = await get_db()
    async with db.execute(
        "SELECT * FROM master_schedule WHERE master_id = ? ORDER BY weekday",
        (master_id,),
    ) as cur:
        return await cur.fetchall()


async def get_master_day_schedule(master_id: int, weekday: int) -> aiosqlite.Row | None:
    db = await get_db()
    async with db.execute(
        "SELECT * FROM master_schedule WHERE master_id = ? AND weekday = ?",
        (master_id, weekday),
    ) as cur:
        return await cur.fetchone()


async def set_master_day(
    master_id: int,
    weekday: int,
    is_working: int | None = None,
    work_start: str | None = None,
    work_end: str | None = None,
) -> None:
    await ensure_master_schedule(master_id)
    db = await get_db()
    sets, params = [], []
    if is_working is not None:
        sets.append("is_working = ?")
        params.append(is_working)
    if work_start is not None:
        sets.append("work_start = ?")
        params.append(work_start)
    if work_end is not None:
        sets.append("work_end = ?")
        params.append(work_end)
    if not sets:
        return
    params.extend([master_id, weekday])
    await db.execute(
        f"UPDATE master_schedule SET {', '.join(sets)} "
        f"WHERE master_id = ? AND weekday = ?",
        params,
    )
    await db.commit()
