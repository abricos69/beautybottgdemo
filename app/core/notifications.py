"""Єдина точка надсилання сповіщень адміністраторам.

Щоб ТИМЧАСОВО вимкнути сповіщення адмінам у ЛС, є два способи:
  1) Кнопка в адмін-панелі «🔔 Сповіщення» (миттєво, без перезапуску).
  2) У .env поставити ADMIN_NOTIFY=false (значення за замовчуванням при першому запуску).

Уся логіка надсилання заявок проходить ТІЛЬКИ через notify_admins(), тому
вмикання/вимикання впливає на весь функціонал з одного місця.
"""
import logging

from aiogram import Bot

from app.config import ADMIN_IDS
from app import db

logger = logging.getLogger(__name__)


async def notify_admins(bot: Bot, text: str) -> None:
    """Надіслати повідомлення всім адмінам, якщо сповіщення увімкнені."""
    if not await db.is_admin_notify_on():
        logger.info("Сповіщення адмінам вимкнені — повідомлення не надіслано.")
        return
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, text)
        except Exception as e:  # noqa: BLE001
            logger.warning("Не вдалося надіслати сповіщення адміну %s: %s", admin_id, e)
