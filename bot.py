"""Точка входу: запуск бота запису до салону краси."""
import asyncio
import logging
import sys

# На Windows консоль може бути в cp1252 — переключаємо вивід на UTF-8,
# інакше логи з кирилицею роняють застосунок (UnicodeEncodeError).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from app import db
from app.config import ADMIN_IDS, BOT_TOKEN, DEMO_MODE
from app.core.scheduler import setup_scheduler
from app.handlers import setup_routers
from app.middlewares import TenantMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


async def set_commands(bot: Bot) -> None:
    commands = [
        BotCommand(command="start", description="Головне меню"),
        BotCommand(command="help", description="Допомога"),
    ]
    if DEMO_MODE:
        commands.append(
            BotCommand(command="reset", description="Очистити демо-пісочницю")
        )
    await bot.set_my_commands(commands)


async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError(
            "BOT_TOKEN не задано. Створіть файл .env (див. .env.example) і впишіть токен."
        )
    if DEMO_MODE:
        logger.info("DEMO_MODE увімкнено: адмін-панель відкрита всім, у кожного — своя пісочниця.")
    elif not ADMIN_IDS:
        logger.warning("ADMIN_IDS порожній — заявки адмінам і адмін-панель працювати не будуть.")

    await db.init_db()
    logger.info("База даних готова.")

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.outer_middleware(TenantMiddleware())
    setup_routers(dp)

    scheduler = setup_scheduler(bot)
    scheduler.start()
    logger.info("Планувальник нагадувань запущено.")

    await set_commands(bot)
    logger.info("Бот запускається (polling)...")
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await db.close_db()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот зупинено.")
