"""Завершення запису: контакти, зміна часу, підтвердження."""
from datetime import datetime, timedelta, date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app import db
from app import keyboards as kb
from app.config import TZ, is_admin
from app.core.notifications import notify_admins
from app.core.slots import (
    fmt_price,
    fmt_datetime_human,
    fmt_date_human,
    is_slot_available,
    now_local,
)
from app.utils import esc
from app.states import BookingFSM
from .helpers import available_slots, save_user, show_confirm

router = Router()


@router.message(BookingFSM.entering_name, F.text)
async def enter_name(message: Message, state: FSMContext):
    if message.text == "❌ Скасувати":
        await state.clear()
        await message.answer("Запис скасовано.", reply_markup=kb.main_menu(is_admin(message.from_user.id)))
        return
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Ім'я надто коротке. Спробуйте ще раз:")
        return
    await state.update_data(name=name)
    await state.set_state(BookingFSM.entering_phone)
    await message.answer(
        "Надішліть номер телефону кнопкою нижче 👇",
        reply_markup=kb.contact_request_kb(),
    )


@router.message(BookingFSM.entering_phone, F.contact)
async def enter_phone_contact(message: Message, state: FSMContext):
    await state.update_data(phone=message.contact.phone_number)
    await save_user(message.from_user.id, state)
    await message.answer("Дякуємо!", reply_markup=kb.remove_kb)
    await show_confirm(message, state)


@router.message(BookingFSM.entering_phone, F.text == "❌ Скасувати")
async def enter_phone_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Запис скасовано.", reply_markup=kb.main_menu(is_admin(message.from_user.id)))


@router.message(BookingFSM.entering_phone, F.text)
async def enter_phone_text(message: Message, state: FSMContext):
    """Дозволяємо ввести телефон текстом, якщо кнопка не спрацювала."""
    phone = message.text.strip()
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) < 7:
        await message.answer(
            "Не схоже на номер. Натисніть кнопку «📱 Надіслати мій номер» або введіть номер цифрами:"
        )
        return
    await state.update_data(phone=phone)
    await save_user(message.from_user.id, state)
    await message.answer("Дякуємо!", reply_markup=kb.remove_kb)
    await show_confirm(message, state)


@router.callback_query(BookingFSM.confirming, F.data == "bk_back_slot")
async def back_to_slot_from_confirm(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    day = date.fromisoformat(data["date"])
    available = await available_slots(data["master_id"], day, data["duration"])
    if not available:
        await state.set_state(BookingFSM.choosing_date)
        await call.message.edit_text(
            "На цей день вільних вікон не залишилося. Оберіть іншу дату:",
            reply_markup=kb.dates_kb(),
        )
        await call.answer()
        return
    await state.set_state(BookingFSM.choosing_slot)
    await call.message.edit_text(
        f"Дата: <b>{fmt_date_human(day)}</b>\nОберіть час:",
        reply_markup=kb.slots_kb(available),
    )
    await call.answer()


@router.callback_query(BookingFSM.confirming, F.data == "bk_confirm")
async def confirm_booking(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    day = data["date"]

    if await db.user_has_booking_on_date(call.from_user.id, day):
        await call.message.edit_text(
            "На цей день у вас вже є запис. Можна записатися на інший день."
        )
        await state.clear()
        await call.answer()
        return
    if not await is_slot_available(data["master_id"], data["start_at"], data["duration"]):
        await call.message.edit_text("На жаль, цей час щойно зайняли. Спробуйте записатися знову.")
        await state.clear()
        await call.answer()
        return

    start_dt = datetime.strptime(data["start_at"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    delta = start_dt - now_local()
    reminded_24 = 1 if delta <= timedelta(hours=24) else 0
    reminded_2 = 1 if delta <= timedelta(hours=2) else 0

    booking_id = await db.create_booking(
        user_id=call.from_user.id,
        user_name=data["name"],
        phone=data["phone"],
        master_id=data["master_id"],
        service_id=data["service_id"],
        start_at=data["start_at"],
        duration=data["duration"],
        reminded_24=reminded_24,
        reminded_2=reminded_2,
    )

    await call.message.edit_text(
        f"✅ <b>Вас записано!</b>\n\n"
        f"👩‍🎨 Майстер: {esc(data['master_name'])}\n"
        f"💅 Послуга: {esc(data['service_name'])} — {fmt_price(data['price'])}\n"
        f"🗓 {fmt_datetime_human(data['start_at'])}\n\n"
        f"Нагадаю за 24 години та за 2 години до візиту.\n"
        f"Скасувати можна в розділі «📋 Мої записи»."
    )
    await call.answer("Готово!")
    await state.clear()

    await call.message.answer(
        "Чим ще можу допомогти? 👇",
        reply_markup=kb.main_menu(is_admin(call.from_user.id)),
    )

    await notify_admins(
        call.bot,
        f"🆕 <b>Новий запис #{booking_id}</b>\n\n"
        f"👤 Ім'я: {esc(data['name'])}\n"
        f"📱 Телефон: {esc(data['phone'])}\n"
        f"👩‍🎨 Майстер: {esc(data['master_name'])}\n"
        f"💅 Послуга: {esc(data['service_name'])} — {fmt_price(data['price'])}\n"
        f"🗓 {fmt_datetime_human(data['start_at'])}",
    )
