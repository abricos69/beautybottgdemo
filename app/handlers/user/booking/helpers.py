"""Спільні хелпери сценарію запису."""
from datetime import date

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app import db
from app import keyboards as kb
from app.core.slots import (
    fmt_price,
    fmt_datetime_human,
    get_free_slots,
    is_slot_available,
)
from app.utils import esc
from app.states import BookingFSM


async def available_slots(master_id: int, day: date, duration: int) -> list[str]:
    """Старти слотів, куди вміщується вся тривалість послуги."""
    return [
        s
        for s in await get_free_slots(master_id, day)
        if await is_slot_available(master_id, f"{day.isoformat()} {s}", duration)
    ]


async def save_user(user_id: int, state: FSMContext) -> None:
    data = await state.get_data()
    await db.upsert_user(user_id, data.get("name", ""), data.get("phone", ""))


async def show_confirm(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    text = (
        "Перевірте дані запису:\n\n"
        f"👩‍🎨 Майстер: <b>{esc(data['master_name'])}</b>\n"
        f"💅 Послуга: <b>{esc(data['service_name'])}</b>\n"
        f"💰 Ціна: <b>{fmt_price(data['price'])}</b>\n"
        f"🗓 Коли: <b>{fmt_datetime_human(data['start_at'])}</b>\n"
        f"👤 Ім'я: {esc(data['name'])}\n"
        f"📱 Телефон: {esc(data['phone'])}\n"
    )
    await state.set_state(BookingFSM.confirming)
    await message.answer(text, reply_markup=kb.confirm_kb())
