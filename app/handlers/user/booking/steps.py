"""Кроки вибору: майстер → послуга → дата → час."""
from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app import db
from app import keyboards as kb
from app.config import is_admin
from app.core.slots import fmt_price, fmt_date_human, is_slot_available
from app.utils import esc
from app.states import BookingFSM
from .helpers import available_slots, show_confirm

router = Router()


@router.message(F.text == "📅 Записатися")
async def booking_start(message: Message, state: FSMContext):
    masters = await db.get_masters(only_active=True)
    if not masters:
        await message.answer("Поки немає доступних майстрів. Завітайте пізніше 🙏")
        return
    await state.clear()
    await state.set_state(BookingFSM.choosing_master)
    await message.answer("Оберіть майстра:", reply_markup=kb.masters_kb(masters))


@router.callback_query(F.data == "bk_cancel")
async def booking_cancel(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("Запис скасовано.")
    await call.message.answer(
        "Головне меню 👇", reply_markup=kb.main_menu(is_admin(call.from_user.id))
    )
    await call.answer()


# --- крок 1: майстер -> послуги ---
@router.callback_query(BookingFSM.choosing_master, F.data.startswith("bk_master:"))
async def choose_master(call: CallbackQuery, state: FSMContext):
    master_id = int(call.data.split(":")[1])
    master = await db.get_master(master_id)
    if not master or not master["active"]:
        await call.answer("Майстер недоступний.", show_alert=True)
        return
    services = await db.get_master_services(master_id, only_active=True)
    if not services:
        await call.answer("У цього майстра поки немає послуг.", show_alert=True)
        return
    await state.update_data(master_id=master_id, master_name=master["name"])
    await state.set_state(BookingFSM.choosing_service)
    await call.message.edit_text(
        f"Майстер: <b>{esc(master['name'])}</b>\nОберіть послугу:",
        reply_markup=kb.services_kb(services),
    )
    await call.answer()


@router.callback_query(BookingFSM.choosing_service, F.data == "bk_back_master")
async def back_to_master(call: CallbackQuery, state: FSMContext):
    masters = await db.get_masters(only_active=True)
    await state.set_state(BookingFSM.choosing_master)
    await call.message.edit_text("Оберіть майстра:", reply_markup=kb.masters_kb(masters))
    await call.answer()


# --- крок 2: послуга -> дата ---
@router.callback_query(BookingFSM.choosing_service, F.data.startswith("bk_service:"))
async def choose_service(call: CallbackQuery, state: FSMContext):
    service_id = int(call.data.split(":")[1])
    service = await db.get_service(service_id)
    if not service or not service["active"]:
        await call.answer("Послуга недоступна.", show_alert=True)
        return
    await state.update_data(
        service_id=service_id,
        service_name=service["name"],
        price=service["price"],
        duration=service["duration"],
    )
    await state.set_state(BookingFSM.choosing_date)
    await call.message.edit_text(
        f"Послуга: <b>{esc(service['name'])}</b> — {fmt_price(service['price'])}\n"
        f"Оберіть дату:",
        reply_markup=kb.dates_kb(),
    )
    await call.answer()


@router.callback_query(BookingFSM.choosing_date, F.data == "bk_back_service")
async def back_to_service(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    services = await db.get_master_services(data["master_id"], only_active=True)
    await state.set_state(BookingFSM.choosing_service)
    await call.message.edit_text(
        f"Майстер: <b>{esc(data['master_name'])}</b>\nОберіть послугу:",
        reply_markup=kb.services_kb(services),
    )
    await call.answer()


# --- крок 3: дата -> слоти ---
@router.callback_query(BookingFSM.choosing_date, F.data.startswith("bk_date:"))
async def choose_date(call: CallbackQuery, state: FSMContext):
    day = date.fromisoformat(call.data.split(":", 1)[1])

    if await db.user_has_booking_on_date(call.from_user.id, day.isoformat()):
        await call.answer(
            "На цей день у вас вже є запис. Оберіть інший день 🙂", show_alert=True
        )
        return

    data = await state.get_data()
    available = await available_slots(data["master_id"], day, data["duration"])
    if not available:
        await call.answer("На цей день вільних вікон немає. Оберіть інший день.", show_alert=True)
        return

    await state.update_data(date=day.isoformat())
    await state.set_state(BookingFSM.choosing_slot)
    await call.message.edit_text(
        f"Дата: <b>{fmt_date_human(day)}</b>\nОберіть час:",
        reply_markup=kb.slots_kb(available),
    )
    await call.answer()


@router.callback_query(BookingFSM.choosing_slot, F.data == "bk_back_date")
async def back_to_date(call: CallbackQuery, state: FSMContext):
    await state.set_state(BookingFSM.choosing_date)
    await call.message.edit_text("Оберіть дату:", reply_markup=kb.dates_kb())
    await call.answer()


# --- крок 4: слот -> контакти/підтвердження ---
@router.callback_query(BookingFSM.choosing_slot, F.data.startswith("bk_slot:"))
async def choose_slot(call: CallbackQuery, state: FSMContext):
    slot = call.data.split(":", 1)[1]
    data = await state.get_data()
    start_at = f"{data['date']} {slot}"

    if not await is_slot_available(data["master_id"], start_at, data["duration"]):
        await call.answer("Цей час щойно зайняли. Оберіть інший.", show_alert=True)
        return

    await state.update_data(slot=slot, start_at=start_at)

    user = await db.get_user(call.from_user.id)
    if user and user["name"] and user["phone"]:
        await state.update_data(name=user["name"], phone=user["phone"])
        await call.message.delete()
        await show_confirm(call.message, state)
        await call.answer()
        return

    await state.set_state(BookingFSM.entering_name)
    await call.message.edit_text("Як вас звати? Напишіть ім'я одним повідомленням:")
    await call.answer()
