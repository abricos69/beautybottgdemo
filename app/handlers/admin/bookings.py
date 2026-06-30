"""Адмінка: перегляд та скасування записів."""
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from app import db
from app import keyboards as kb
from app.config import is_admin
from app.core.slots import fmt_datetime_human
from app.utils import esc

router = Router()


def _render(bookings) -> str:
    lines = ["📖 <b>Майбутні записи</b>\n"]
    for b in bookings:
        lines.append(
            f"#{b['id']} · {fmt_datetime_human(b['start_at'])}\n"
            f"   {esc(b['service_name'])} · {esc(b['master_name'])}\n"
            f"   👤 {esc(b['user_name'])} · 📱 {esc(b['phone'])}\n"
        )
    return "\n".join(lines)


async def _show_list(call: CallbackQuery):
    bookings = await db.get_upcoming_bookings(limit=30)
    if not bookings:
        await call.message.edit_text(
            "📖 Майбутніх записів немає.", reply_markup=kb.back_to_admin_kb()
        )
        return
    await call.message.edit_text(_render(bookings), reply_markup=kb.admin_bookings_kb(bookings))


@router.callback_query(F.data == "adm_bookings")
async def admin_bookings(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    await _show_list(call)
    await call.answer()


@router.callback_query(F.data.startswith("adm_bk_cancel:"))
async def admin_cancel_booking(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    booking_id = int(call.data.split(":")[1])
    booking = await db.get_booking(booking_id)
    if not booking or booking["status"] != "active":
        await call.answer("Запис уже скасовано або не знайдено.", show_alert=True)
        return
    await db.cancel_booking(booking_id)
    await call.answer(f"Запис #{booking_id} скасовано")

    # Сповіщаємо клієнта про скасування.
    try:
        await call.bot.send_message(
            booking["user_id"],
            f"⚠️ <b>Ваш запис скасовано салоном</b>\n\n"
            f"💅 {esc(booking['service_name'])}\n"
            f"👩‍🎨 Майстер: {esc(booking['master_name'])}\n"
            f"🗓 {fmt_datetime_human(booking['start_at'])}\n\n"
            f"Зв'яжіться з нами або запишіться знову через бота.",
        )
    except Exception:  # noqa: BLE001
        pass

    await _show_list(call)
