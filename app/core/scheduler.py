"""Планувальник нагадувань за 24 години та за 2 години до візиту."""
import logging
from datetime import datetime, timedelta

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app import db
from app.config import TZ, DEMO_MODE, DEMO_CLEANUP_EVERY_MINUTES
from app.utils import esc
from app.core.slots import fmt_datetime_human, now_local

logger = logging.getLogger(__name__)


async def _check_reminders(bot: Bot) -> None:
    now = now_local()
    bookings = await db.get_active_future_bookings()
    for b in bookings:
        try:
            start = datetime.strptime(b["start_at"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
        except ValueError:
            continue
        if start <= now:
            continue
        delta = start - now

        if not b["reminded_24"] and delta <= timedelta(hours=24):
            await _send_reminder(bot, b, "за 24 години")
            await db.mark_reminded(b["id"], "24")

        if not b["reminded_2"] and delta <= timedelta(hours=2):
            await _send_reminder(bot, b, "за 2 години")
            await db.mark_reminded(b["id"], "2")


async def _send_reminder(bot: Bot, booking, when_text: str) -> None:
    full = await db.get_booking(booking["id"])
    if not full:
        return
    try:
        await bot.send_message(
            booking["user_id"],
            f"⏰ <b>Нагадування {when_text}</b>\n\n"
            f"💅 {esc(full['service_name'])}\n"
            f"👩‍🎨 Майстер: {esc(full['master_name'])}\n"
            f"🗓 {fmt_datetime_human(full['start_at'])}\n\n"
            f"Якщо плани змінилися — скасуйте запис у «📋 Мої записи».",
        )
    except Exception as e:  # noqa: BLE001
        logger.warning("Не вдалося надіслати нагадування користувачу %s: %s",
                       booking["user_id"], e)


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=TZ)
    if DEMO_MODE:
        # У демо нагадування не потрібні (пісочниці тимчасові й безконтекстні
        # для фонового сканування). Замість цього періодично чистимо застарілі
        # пісочниці, щоб не забивати диск.
        scheduler.add_job(
            db.cleanup_demo_sessions,
            "interval",
            minutes=DEMO_CLEANUP_EVERY_MINUTES,
            id="demo_cleanup",
            max_instances=1,
            coalesce=True,
        )
    else:
        scheduler.add_job(
            _check_reminders,
            "interval",
            minutes=1,
            args=[bot],
            id="reminders",
            max_instances=1,
            coalesce=True,
        )
    return scheduler
