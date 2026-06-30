"""Розрахунок вільних слотів та хелпери форматування (українською)."""
from datetime import datetime, timedelta, date

from app.config import TZ, CURRENCY
from app import db

WEEKDAYS_UA = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"]
MONTHS_UA = [
    "", "січня", "лютого", "березня", "квітня", "травня", "червня",
    "липня", "серпня", "вересня", "жовтня", "листопада", "грудня",
]


def now_local() -> datetime:
    return datetime.now(TZ)


def fmt_price(price: int) -> str:
    return f"{price} {CURRENCY}" if price and price > 0 else "ціна уточнюється"


def fmt_date_human(d: date) -> str:
    return f"{WEEKDAYS_UA[d.weekday()]}, {d.day} {MONTHS_UA[d.month]}"


def fmt_datetime_human(start_at: str) -> str:
    """'YYYY-MM-DD HH:MM' -> 'Пн, 1 липня о 14:00'."""
    dt = datetime.strptime(start_at, "%Y-%m-%d %H:%M")
    return f"{fmt_date_human(dt.date())} о {dt.strftime('%H:%M')}"


def _parse_hhmm(value: str) -> tuple[int, int]:
    h, m = value.split(":")
    return int(h), int(m)


async def _master_day_hours(master_id: int, day: date) -> tuple[str, str] | None:
    """Робочі години майстра у конкретний день або None, якщо вихідний."""
    sched = await db.get_master_day_schedule(master_id, day.weekday())
    if sched is None:
        return (
            await db.get_setting("work_start", "09:00"),
            await db.get_setting("work_end", "20:00"),
        )
    if not sched["is_working"]:
        return None
    return sched["work_start"], sched["work_end"]


async def get_free_slots(master_id: int, day: date) -> list[str]:
    """Повертає список вільних стартів слотів 'HH:MM' для майстра на день.

    Враховує індивідуальний графік майстра (робочі години та вихідні дні).
    Фінальна перевірка вмістимості послуги робиться через is_slot_available().
    """
    hours = await _master_day_hours(master_id, day)
    if hours is None:
        return []  # вихідний у майстра
    work_start, work_end = hours
    slot_minutes = int(await db.get_setting("slot_minutes", "60"))

    sh, sm = _parse_hhmm(work_start)
    eh, em = _parse_hhmm(work_end)

    day_start = datetime(day.year, day.month, day.day, sh, sm, tzinfo=TZ)
    day_end = datetime(day.year, day.month, day.day, eh, em, tzinfo=TZ)

    bookings = await db.get_bookings_by_master_date(master_id, day.isoformat())
    busy: list[tuple[datetime, datetime]] = []
    for b in bookings:
        bs = datetime.strptime(b["start_at"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
        be = bs + timedelta(minutes=b["duration"])
        busy.append((bs, be))

    now = now_local()
    slots: list[str] = []
    cur = day_start
    step = timedelta(minutes=slot_minutes)
    while cur + step <= day_end + timedelta(minutes=1):
        if cur >= day_end:
            break
        if cur <= now:
            cur += step
            continue
        slot_end = cur + step
        overlaps = any(cur < be and slot_end > bs for bs, be in busy)
        if not overlaps:
            slots.append(cur.strftime("%H:%M"))
        cur += step
    return slots


async def is_slot_available(master_id: int, start_at: str, duration: int) -> bool:
    """Перевіряє, що послуга тривалістю duration вміститься з цього старту
    і не перетинається з іншими записами та робочими годинами."""
    start = datetime.strptime(start_at, "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    end = start + timedelta(minutes=duration)

    if start <= now_local():
        return False

    hours = await _master_day_hours(master_id, start.date())
    if hours is None:
        return False  # вихідний у майстра
    work_start, work_end = hours
    sh, sm = _parse_hhmm(work_start)
    eh, em = _parse_hhmm(work_end)
    day_start = datetime(start.year, start.month, start.day, sh, sm, tzinfo=TZ)
    day_end = datetime(start.year, start.month, start.day, eh, em, tzinfo=TZ)
    if start < day_start or end > day_end:
        return False

    bookings = await db.get_bookings_by_master_date(master_id, start.date().isoformat())
    for b in bookings:
        bs = datetime.strptime(b["start_at"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
        be = bs + timedelta(minutes=b["duration"])
        if start < be and end > bs:
            return False
    return True
