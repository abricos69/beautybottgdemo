"""Адмінка: індивідуальний графік майстрів та загальні налаштування часу."""
import re

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app import db
from app import keyboards as kb
from app.config import is_admin
from app.core.slots import WEEKDAYS_UA
from app.utils import esc
from app.states import AdminMasterDayFSM, AdminScheduleFSM

router = Router()

TIME_RE = re.compile(r"([01]?\d|2[0-3]):[0-5]\d")

SCHEDULE_TITLES = {
    "work_start": "час початку роботи (формат ГГ:ХХ, напр. 09:00)",
    "work_end": "час кінця роботи (формат ГГ:ХХ, напр. 20:00)",
    "slot_minutes": "довжину слота у хвилинах (число)",
}


def _norm_time(value: str) -> str:
    h, m = value.split(":")
    return f"{int(h):02d}:{m}"


# -------------------------------------------------- графік конкретного майстра
@router.callback_query(F.data.startswith("adm_mst_sched:"))
async def admin_master_schedule(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    mid = int(call.data.split(":")[1])
    m = await db.get_master(mid)
    if not m:
        await call.answer("Майстра не знайдено.", show_alert=True)
        return
    await db.ensure_master_schedule(mid)
    schedule = await db.get_master_schedule(mid)
    await call.message.edit_text(
        f"🗓 <b>Графік: {esc(m['name'])}</b>\n"
        f"Натисніть день, щоб змінити години або зробити вихідним:",
        reply_markup=kb.master_schedule_kb(mid, schedule),
    )
    await call.answer()


async def _show_master_day(call: CallbackQuery, mid: int, wd: int):
    day = await db.get_master_day_schedule(mid, wd)
    m = await db.get_master(mid)
    if day and day["is_working"]:
        status = f"робочий, {day['work_start']}–{day['work_end']}"
        working = True
    else:
        status = "вихідний"
        working = False
    await call.message.edit_text(
        f"🗓 <b>{esc(m['name'])} — {WEEKDAYS_UA[wd]}</b>\nЗараз: {status}",
        reply_markup=kb.master_day_kb(mid, wd, working),
    )


@router.callback_query(F.data.startswith("adm_mst_day:"))
async def admin_master_day(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    _, mid, wd = call.data.split(":")
    await _show_master_day(call, int(mid), int(wd))
    await call.answer()


@router.callback_query(F.data.startswith("adm_mst_dtog:"))
async def admin_master_day_toggle(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    _, mid, wd = call.data.split(":")
    mid, wd = int(mid), int(wd)
    day = await db.get_master_day_schedule(mid, wd)
    new_val = 0 if (day and day["is_working"]) else 1
    await db.set_master_day(mid, wd, is_working=new_val)
    await _show_master_day(call, mid, wd)
    await call.answer("Збережено")


@router.callback_query(F.data.startswith("adm_mst_dstart:"))
async def admin_master_day_start(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    _, mid, wd = call.data.split(":")
    await state.set_state(AdminMasterDayFSM.edit_value)
    await state.update_data(day_mid=int(mid), day_wd=int(wd), day_field="work_start")
    await call.message.edit_text("Введіть час початку роботи (ГГ:ХХ, напр. 09:00):")
    await call.answer()


@router.callback_query(F.data.startswith("adm_mst_dend:"))
async def admin_master_day_end(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    _, mid, wd = call.data.split(":")
    await state.set_state(AdminMasterDayFSM.edit_value)
    await state.update_data(day_mid=int(mid), day_wd=int(wd), day_field="work_end")
    await call.message.edit_text("Введіть час кінця роботи (ГГ:ХХ, напр. 20:00):")
    await call.answer()


@router.message(AdminMasterDayFSM.edit_value, F.text)
async def admin_master_day_value(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    value = message.text.strip()
    if not TIME_RE.fullmatch(value):
        await message.answer("Формат часу ГГ:ХХ, напр. 09:00. Ще раз:")
        return
    value = _norm_time(value)
    data = await state.get_data()
    mid, wd, field = data["day_mid"], data["day_wd"], data["day_field"]

    day = await db.get_master_day_schedule(mid, wd)
    ws = value if field == "work_start" else day["work_start"]
    we = value if field == "work_end" else day["work_end"]
    if ws >= we:
        await message.answer("Кінець робочого дня має бути пізніше початку. Ще раз:")
        return

    await db.set_master_day(mid, wd, **{field: value})
    await state.clear()
    m = await db.get_master(mid)
    day = await db.get_master_day_schedule(mid, wd)
    await message.answer(
        f"✅ Збережено.\n🗓 <b>{esc(m['name'])} — {WEEKDAYS_UA[wd]}</b>: "
        f"{day['work_start']}–{day['work_end']}",
        reply_markup=kb.master_day_kb(mid, wd, bool(day["is_working"])),
    )


# ----------------------------------------------- загальні години / слот -----
@router.callback_query(F.data == "adm_schedule")
async def admin_schedule(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    ws = await db.get_setting("work_start")
    we = await db.get_setting("work_end")
    sm = await db.get_setting("slot_minutes")
    await call.message.edit_text(
        f"🕒 <b>Загальні налаштування часу</b>\n\n"
        f"Довжина слота: {sm} хв (для всіх майстрів)\n"
        f"Години за замовчуванням: {ws}–{we} (для нових майстрів)\n\n"
        f"💡 Години та вихідні кожного майстра налаштовуються окремо:\n"
        f"«Майстри» → обрати майстра → «🗓 Графік роботи».\n\nЩо змінити?",
        reply_markup=kb.admin_schedule_kb(),
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm_sch_edit:"))
async def admin_schedule_edit(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    key = call.data.split(":")[1]
    await state.set_state(AdminScheduleFSM.edit_value)
    await state.update_data(sch_key=key)
    await call.message.edit_text(f"Введіть {SCHEDULE_TITLES[key]}:")
    await call.answer()


@router.message(AdminScheduleFSM.edit_value, F.text)
async def admin_schedule_value(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    data = await state.get_data()
    key = data["sch_key"]
    value = message.text.strip()

    if key in ("work_start", "work_end"):
        if not TIME_RE.fullmatch(value):
            await message.answer("Формат часу ГГ:ХХ, напр. 09:00. Ще раз:")
            return
        value = _norm_time(value)
    else:  # slot_minutes
        if not value.isdigit() or int(value) <= 0:
            await message.answer("Потрібне додатне число. Ще раз:")
            return

    await db.set_setting(key, value)
    await state.clear()
    ws = await db.get_setting("work_start")
    we = await db.get_setting("work_end")
    sm = await db.get_setting("slot_minutes")
    await message.answer(
        f"✅ Збережено.\n\n🕒 <b>Загальні налаштування часу</b>\n"
        f"Довжина слота: {sm} хв\nГодини за замовчуванням: {ws}–{we}",
        reply_markup=kb.admin_schedule_kb(),
    )
