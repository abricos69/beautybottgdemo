"""Підключення до SQLite, схема та ініціалізація БД."""
import aiosqlite

from app.config import (
    DB_PATH,
    ADMIN_NOTIFY_DEFAULT,
    DEFAULT_WORK_START,
    DEFAULT_WORK_END,
    DEFAULT_SLOT_MINUTES,
)

_db: aiosqlite.Connection | None = None


async def get_db() -> aiosqlite.Connection:
    global _db
    if _db is None:
        _db = await aiosqlite.connect(DB_PATH)
        _db.row_factory = aiosqlite.Row
        await _db.execute("PRAGMA foreign_keys = ON")
    return _db


async def close_db() -> None:
    global _db
    if _db is not None:
        await _db.close()
        _db = None


SCHEMA = """
CREATE TABLE IF NOT EXISTS masters (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    active      INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS services (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category    TEXT NOT NULL DEFAULT '',
    price       INTEGER NOT NULL DEFAULT 0,   -- 0 = "ціна уточнюється"
    duration    INTEGER NOT NULL DEFAULT 60,  -- хвилин
    active      INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS master_services (
    master_id   INTEGER NOT NULL REFERENCES masters(id) ON DELETE CASCADE,
    service_id  INTEGER NOT NULL REFERENCES services(id) ON DELETE CASCADE,
    PRIMARY KEY (master_id, service_id)
);

CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY,
    name        TEXT NOT NULL DEFAULT '',
    phone       TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS bookings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    user_name   TEXT NOT NULL,
    phone       TEXT NOT NULL,
    master_id   INTEGER NOT NULL,
    service_id  INTEGER NOT NULL,
    start_at    TEXT NOT NULL,              -- 'YYYY-MM-DD HH:MM' (локальний час)
    duration    INTEGER NOT NULL,          -- хвилин
    status      TEXT NOT NULL DEFAULT 'active',  -- active | cancelled
    reminded_24 INTEGER NOT NULL DEFAULT 0,
    reminded_2  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS master_schedule (
    master_id   INTEGER NOT NULL REFERENCES masters(id) ON DELETE CASCADE,
    weekday     INTEGER NOT NULL,           -- 0=Пн ... 6=Нд
    is_working  INTEGER NOT NULL DEFAULT 1,
    work_start  TEXT NOT NULL,              -- 'HH:MM'
    work_end    TEXT NOT NULL,              -- 'HH:MM'
    PRIMARY KEY (master_id, weekday)
);
"""


async def init_db() -> None:
    # Локальні імпорти, щоб уникнути циклічних залежностей.
    from .settings import ensure_setting
    from .seed import seed_if_empty
    from .schedule import backfill_schedules

    db = await get_db()
    await db.executescript(SCHEMA)
    await db.commit()

    await ensure_setting("work_start", DEFAULT_WORK_START)
    await ensure_setting("work_end", DEFAULT_WORK_END)
    await ensure_setting("slot_minutes", str(DEFAULT_SLOT_MINUTES))
    await ensure_setting("admin_notify", "1" if ADMIN_NOTIFY_DEFAULT else "0")
    await db.commit()

    await seed_if_empty()
    await backfill_schedules()
