"""Підключення до SQLite, схема та ініціалізація БД.

Звичайний режим: одне глобальне з'єднання (DB_PATH).

DEMO_MODE: окрема БД-«пісочниця» на кожного користувача (tenant). `get_db()`
обирає з'єднання за `current_user_id`, лениво створює й засіває пісочницю при
першому зверненні, а застарілі (неактивні довше TTL) прибирає
`cleanup_demo_sessions()`. Завдяки тому, що ВЕСЬ слой даних ходить через
`get_db()`, решта коду (запити, хендлери) не знає про мультитенантність.
"""
import asyncio
import logging
import os
import time

import aiosqlite

from app.config import (
    DB_PATH,
    DEMO_MODE,
    DEMO_DB_DIR,
    DEMO_TTL_MINUTES,
    ADMIN_NOTIFY_DEFAULT,
    DEFAULT_WORK_START,
    DEFAULT_WORK_END,
    DEFAULT_SLOT_MINUTES,
)
from app.context import current_user_id

logger = logging.getLogger(__name__)

# Звичайний режим — одне з'єднання.
_db: aiosqlite.Connection | None = None

# Демо — з'єднання та час останньої активності по кожному tenant.
_demo_conns: dict[int, aiosqlite.Connection] = {}
_demo_last_active: dict[int, float] = {}


async def _connect(path: str) -> aiosqlite.Connection:
    conn = await aiosqlite.connect(path)
    conn.row_factory = aiosqlite.Row
    await conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _demo_db_path(tenant: int) -> str:
    return os.path.join(DEMO_DB_DIR, f"demo_{tenant}.db")


async def _remove_db_file(path: str) -> bool:
    """Видалити файл БД. На Windows хендл після close() може звільнятися з
    затримкою (WinError 32) — робимо кілька спроб. Повертає True, якщо файлу
    більше немає."""
    for attempt in range(10):
        try:
            os.remove(path)
            return True
        except FileNotFoundError:
            return True
        except PermissionError:
            await asyncio.sleep(0.1 * (attempt + 1))
    logger.warning("Не вдалося видалити файл пісочниці %s (зайнятий).", path)
    return False


async def get_db() -> aiosqlite.Connection:
    if not DEMO_MODE:
        global _db
        if _db is None:
            _db = await _connect(DB_PATH)
        return _db

    tenant = current_user_id.get()
    if tenant is None:
        raise RuntimeError(
            "DEMO_MODE: немає контексту користувача (current_user_id не встановлено). "
            "Звернення до БД має відбуватися всередині обробки апдейта."
        )
    conn = _demo_conns.get(tenant)
    if conn is None:
        os.makedirs(DEMO_DB_DIR, exist_ok=True)
        conn = await _connect(_demo_db_path(tenant))
        # Зберігаємо з'єднання ДО ініціалізації: під час _init_current_connection()
        # вкладені виклики get_db() мають повертати це ж conn (без рекурсії).
        _demo_conns[tenant] = conn
        await _init_current_connection()
    _demo_last_active[tenant] = time.time()
    return conn


async def close_db() -> None:
    global _db
    if _db is not None:
        await _db.close()
        _db = None
    for conn in _demo_conns.values():
        await conn.close()
    _demo_conns.clear()
    _demo_last_active.clear()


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


async def _init_current_connection() -> None:
    """Створює схему та початкові дані на ПОТОЧНОМУ з'єднанні (get_db()).

    Ідемпотентно: схема — IF NOT EXISTS, налаштування — INSERT OR IGNORE,
    seed — лише коли БД порожня. Тому безпечно викликати і на новій пісочниці,
    і повторно на наявному файлі (наприклад, після перезапуску процесу).
    """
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


async def init_db() -> None:
    if DEMO_MODE:
        # Глобальної БД немає — пісочниці створюються лениво в get_db().
        os.makedirs(DEMO_DB_DIR, exist_ok=True)
        return
    await _init_current_connection()


async def reset_demo_session(tenant: int) -> None:
    """Прибрати пісочницю користувача: закрити з'єднання й видалити файл.

    Наступне звернення get_db() створить нову чисту пісочницю із seed-даними.
    """
    conn = _demo_conns.pop(tenant, None)
    _demo_last_active.pop(tenant, None)
    if conn is not None:
        await conn.close()
    await _remove_db_file(_demo_db_path(tenant))


async def cleanup_demo_sessions() -> int:
    """Видалити пісочниці, неактивні довше TTL. Повертає кількість прибраних."""
    if not DEMO_MODE:
        return 0
    ttl = DEMO_TTL_MINUTES * 60
    now = time.time()
    removed = 0

    # 1) Активні з'єднання цього запуску.
    for tenant in list(_demo_conns):
        if now - _demo_last_active.get(tenant, 0) > ttl:
            await reset_demo_session(tenant)
            removed += 1

    # 2) «Осиротілі» файли з минулих запусків (немає відкритого з'єднання).
    try:
        names = os.listdir(DEMO_DB_DIR)
    except FileNotFoundError:
        names = []
    for name in names:
        if not (name.startswith("demo_") and name.endswith(".db")):
            continue
        try:
            tenant = int(name[len("demo_"):-len(".db")])
        except ValueError:
            continue
        if tenant in _demo_conns:
            continue
        path = os.path.join(DEMO_DB_DIR, name)
        try:
            stale = now - os.path.getmtime(path) > ttl
        except FileNotFoundError:
            continue
        if stale and await _remove_db_file(path):
            removed += 1
    return removed
