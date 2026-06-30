"""Єдина точка надсилання сповіщень адміністраторам.

Щоб ТИМЧАСОВО вимкнути сповіщення адмінам у ЛС, є два способи:
  1) Кнопка в адмін-панелі «🔔 Сповіщення» (миттєво, без перезапуску).
  2) У .env поставити ADMIN_NOTIFY=false (значення за замовчуванням при першому запуску).

Уся логіка надсилання заявок проходить ТІЛЬКИ через notify_admins(), тому
вмикання/вимикання впливає на весь функціонал з одного місця.
"""
import logging

from aiogram import Bot

from app.config import ADMIN_IDS, DEMO_MODE
from app.context import current_user_id
from app import db

logger = logging.getLogger(__name__)


async def notify_admins(bot: Bot, text: str) -> None:
    """Надіслати повідомлення «адмінам», якщо сповіщення увімкнені.

    У DEMO_MODE «адмін» — це сам користувач пісочниці, тож заявка приходить
    йому ж: він бачить, який вигляд має сповіщення реального адміністратора.
    """
    if not await db.is_admin_notify_on():
        logger.info("Сповіщення адмінам вимкнені — повідомлення не надіслано.")
        return
    if DEMO_MODE:
        uid = current_user_id.get()
        recipients = [uid] if uid is not None else []
    else:
        recipients = ADMIN_IDS
    for admin_id in recipients:
        try:
            await bot.send_message(admin_id, text)
        except Exception as e:  # noqa: BLE001
            logger.warning("Не вдалося надіслати сповіщення адміну %s: %s", admin_id, e)
