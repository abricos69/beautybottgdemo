"""Загальні хендлери: /start, /help, /cancel, fallback."""
from aiogram import F, Router
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app import db
from app import keyboards as kb
from app.config import is_admin, DEMO_MODE

router = Router()

GREETING = (
    "💇‍♀️ <b>Салон краси</b>\n\n"
    "Я допоможу записатися до майстра за кілька кроків.\n"
    "Оберіть дію в меню нижче 👇"
)

DEMO_NOTE = (
    "\n\n🧪 <b>Демо-режим.</b>\n"
    "Адмін-панель відкрита — можна змінювати послуги, майстрів і графік. "
    "Усе працює у вашій особистій пісочниці й не впливає на інших. "
    "Команда /reset очистить її та поверне початкові дані."
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    text = GREETING + (DEMO_NOTE if DEMO_MODE else "")
    await message.answer(
        text, reply_markup=kb.main_menu(is_admin(message.from_user.id))
    )


@router.message(Command("reset"))
async def cmd_reset(message: Message, state: FSMContext):
    if not DEMO_MODE:
        return
    await state.clear()
    await db.reset_demo_session(message.from_user.id)
    await message.answer(
        "🧹 Вашу демо-пісочницю очищено — повернуто початкові дані.\n\n"
        + GREETING,
        reply_markup=kb.main_menu(is_admin(message.from_user.id)),
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Дію скасовано. Повернення в меню 👇",
        reply_markup=kb.main_menu(is_admin(message.from_user.id)),
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "📅 «Записатися» — обрати майстра, послугу та час.\n"
        "📋 «Мої записи» — переглянути та скасувати записи.\n"
        "💰 «Послуги та ціни» — прайс салону.\n\n"
        "За 24 години та за 2 години до візиту я надішлю нагадування."
    )


# Реєструється ОСТАННІМ. Спрацьовує лише поза сценаріями (state == None):
# будь-який нерозпізнаний ввід повертає користувача в меню.
@router.message(StateFilter(None))
async def fallback(message: Message):
    await message.answer(
        "Не зовсім зрозумів 🙂 Оберіть дію в меню нижче 👇",
        reply_markup=kb.main_menu(is_admin(message.from_user.id)),
    )
