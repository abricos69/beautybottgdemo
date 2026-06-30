"""Мої записи та прайс-лист."""
from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from app import db
from app import keyboards as kb
from app.core.notifications import notify_admins
from app.core.slots import fmt_price, fmt_datetime_human
from app.utils import esc

router = Router()


# --------------------------------------------------------- послуги та ціни ----
@router.message(F.text == "💰 Послуги та ціни")
async def show_price_list(message: Message):
    services = await db.get_services(only_active=True)
    if not services:
        await message.answer("Список послуг поки порожній.")
        return
    lines: list[str] = ["💰 <b>Послуги та ціни</b>\n"]
    current_cat = None
    for s in services:
        if s["category"] != current_cat:
            current_cat = s["category"]
            lines.append(f"\n<b>{esc(current_cat or 'Інше')}</b>")
        dur = f" · {s['duration']} хв" if s["duration"] else ""
        lines.append(f"• {esc(s['name'])} — {fmt_price(s['price'])}{dur}")
    await message.answer("\n".join(lines))


# --------------------------------------------------------------- мої записи ----
@router.message(F.text == "📋 Мої записи")
async def show_my_bookings(message: Message):
    bookings = await db.get_user_bookings(message.from_user.id, upcoming_only=True)
    if not bookings:
        await message.answer("У вас немає майбутніх записів.")
        return
    lines = ["📋 <b>Ваші записи</b>\n"]
    for b in bookings:
        lines.append(
            f"#{b['id']} — {esc(b['service_name'])}\n"
            f"   Майстер: {esc(b['master_name'])}\n"
            f"   🗓 {fmt_datetime_human(b['start_at'])}\n"
        )
    await message.answer("\n".join(lines), reply_markup=kb.my_bookings_kb(bookings))


@router.callback_query(F.data.startswith("bk_user_cancel:"))
async def user_cancel_booking(call: CallbackQuery):
    booking_id = int(call.data.split(":")[1])
    booking = await db.get_booking(booking_id)
    if not booking or booking["user_id"] != call.from_user.id:
        await call.answer("Запис не знайдено.", show_alert=True)
        return
    if booking["status"] != "active":
        await call.answer("Запис вже скасовано.", show_alert=True)
        return
    await db.cancel_booking(booking_id)
    await call.message.edit_text("✅ Запис скасовано.")
    await call.answer()
    await notify_admins(
        call.bot,
        f"❌ <b>Скасування запису #{booking_id}</b>\n"
        f"Клієнт: {esc(booking['user_name'])} ({esc(booking['phone'])})\n"
        f"Послуга: {esc(booking['service_name'])}\n"
        f"Майстер: {esc(booking['master_name'])}\n"
        f"Було: {fmt_datetime_human(booking['start_at'])}",
    )
