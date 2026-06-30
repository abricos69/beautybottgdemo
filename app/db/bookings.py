"""Записи клієнтів."""
import aiosqlite

from .base import get_db

_JOINED = (
    "SELECT b.*, m.name AS master_name, s.name AS service_name "
    "FROM bookings b "
    "JOIN masters m ON m.id = b.master_id "
    "JOIN services s ON s.id = b.service_id "
)


async def get_bookings_by_master_date(master_id: int, date_str: str) -> list[aiosqlite.Row]:
    """Активні записи майстра на конкретну дату (date_str = 'YYYY-MM-DD')."""
    db = await get_db()
    async with db.execute(
        "SELECT * FROM bookings "
        "WHERE master_id = ? AND status = 'active' AND substr(start_at, 1, 10) = ? "
        "ORDER BY start_at",
        (master_id, date_str),
    ) as cur:
        return await cur.fetchall()


async def user_has_booking_on_date(user_id: int, date_str: str) -> bool:
    db = await get_db()
    async with db.execute(
        "SELECT 1 FROM bookings "
        "WHERE user_id = ? AND status = 'active' AND substr(start_at, 1, 10) = ?",
        (user_id, date_str),
    ) as cur:
        return await cur.fetchone() is not None


async def create_booking(
    user_id: int,
    user_name: str,
    phone: str,
    master_id: int,
    service_id: int,
    start_at: str,
    duration: int,
    reminded_24: int,
    reminded_2: int,
) -> int:
    db = await get_db()
    cur = await db.execute(
        "INSERT INTO bookings(user_id, user_name, phone, master_id, service_id, "
        "start_at, duration, reminded_24, reminded_2) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user_id, user_name, phone, master_id, service_id,
         start_at, duration, reminded_24, reminded_2),
    )
    await db.commit()
    return cur.lastrowid


async def get_user_bookings(user_id: int, upcoming_only: bool = True) -> list[aiosqlite.Row]:
    db = await get_db()
    q = _JOINED + "WHERE b.user_id = ? AND b.status = 'active'"
    if upcoming_only:
        q += " AND b.start_at >= datetime('now', 'localtime')"
    q += " ORDER BY b.start_at"
    async with db.execute(q, (user_id,)) as cur:
        return await cur.fetchall()


async def get_booking(booking_id: int) -> aiosqlite.Row | None:
    db = await get_db()
    async with db.execute(_JOINED + "WHERE b.id = ?", (booking_id,)) as cur:
        return await cur.fetchone()


async def cancel_booking(booking_id: int) -> None:
    db = await get_db()
    await db.execute(
        "UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,)
    )
    await db.commit()


async def get_upcoming_bookings(limit: int = 30) -> list[aiosqlite.Row]:
    db = await get_db()
    async with db.execute(
        _JOINED
        + "WHERE b.status = 'active' AND b.start_at >= datetime('now', 'localtime') "
        "ORDER BY b.start_at LIMIT ?",
        (limit,),
    ) as cur:
        return await cur.fetchall()


async def get_active_future_bookings() -> list[aiosqlite.Row]:
    """Для планувальника нагадувань."""
    db = await get_db()
    async with db.execute("SELECT * FROM bookings WHERE status = 'active'") as cur:
        return await cur.fetchall()


async def mark_reminded(booking_id: int, which: str) -> None:
    field = "reminded_24" if which == "24" else "reminded_2"
    db = await get_db()
    await db.execute(f"UPDATE bookings SET {field} = 1 WHERE id = ?", (booking_id,))
    await db.commit()


async def get_active_bookings_full(upcoming_only: bool = True) -> list[aiosqlite.Row]:
    """Активні записи з ціною/майстром/послугою — для експорту."""
    db = await get_db()
    q = (
        "SELECT b.id, b.start_at, b.duration, b.user_name, b.phone, b.status, "
        "m.name AS master_name, s.name AS service_name, s.price AS price "
        "FROM bookings b "
        "JOIN masters m ON m.id = b.master_id "
        "JOIN services s ON s.id = b.service_id "
        "WHERE b.status = 'active'"
    )
    if upcoming_only:
        q += " AND b.start_at >= datetime('now', 'localtime')"
    q += " ORDER BY b.start_at"
    async with db.execute(q) as cur:
        return await cur.fetchall()


async def get_bookings_in_range(date_from: str, date_to: str) -> list[aiosqlite.Row]:
    """Активні записи з датою візиту в діапазоні [date_from, date_to] (включно)."""
    db = await get_db()
    async with db.execute(
        "SELECT b.id, b.start_at, b.user_name, b.phone, "
        "m.name AS master_name, s.name AS service_name, s.price AS price "
        "FROM bookings b "
        "JOIN masters m ON m.id = b.master_id "
        "JOIN services s ON s.id = b.service_id "
        "WHERE b.status = 'active' "
        "AND substr(b.start_at, 1, 10) BETWEEN ? AND ? "
        "ORDER BY b.start_at",
        (date_from, date_to),
    ) as cur:
        return await cur.fetchall()
