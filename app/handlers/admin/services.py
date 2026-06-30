"""Адмінка: керування послугами."""
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app import db
from app import keyboards as kb
from app.config import is_admin
from app.core.slots import fmt_price
from app.utils import esc
from app.states import AdminServiceFSM

router = Router()

FIELD_TITLES = {
    "name": "назву",
    "price": "ціну (число, 0 — «ціна уточнюється»)",
    "duration": "тривалість у хвилинах (число)",
    "category": "категорію",
    "description": "опис",
}


def _service_card(s) -> str:
    return (
        f"💅 <b>{esc(s['name'])}</b>\n"
        f"Категорія: {esc(s['category'] or '—')}\n"
        f"Ціна: {fmt_price(s['price'])}\n"
        f"Тривалість: {s['duration']} хв\n"
        f"Опис: {esc(s['description'] or '—')}"
    )


@router.callback_query(F.data == "adm_services")
async def admin_services(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    services = await db.get_services(only_active=True)
    await call.message.edit_text(
        "💅 <b>Послуги</b>\nОберіть послугу для редагування або додайте нову:",
        reply_markup=kb.admin_services_kb(services),
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm_srv:"))
async def admin_service_detail(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    sid = int(call.data.split(":")[1])
    s = await db.get_service(sid)
    if not s:
        await call.answer("Послугу не знайдено.", show_alert=True)
        return
    await call.message.edit_text(
        f"{_service_card(s)}\n\nЩо змінити?", reply_markup=kb.admin_service_edit_kb(sid)
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm_srv_edit:"))
async def admin_service_edit(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    _, field, sid = call.data.split(":")
    await state.set_state(AdminServiceFSM.edit_value)
    await state.update_data(edit_field=field, edit_service_id=int(sid))
    await call.message.edit_text(f"Введіть нове значення — {FIELD_TITLES[field]}:")
    await call.answer()


@router.message(AdminServiceFSM.edit_value, F.text)
async def admin_service_edit_value(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    data = await state.get_data()
    field = data["edit_field"]
    sid = data["edit_service_id"]
    value: object = message.text.strip()

    if field in ("price", "duration"):
        if not value.isdigit():
            await message.answer("Потрібне число. Спробуйте ще раз:")
            return
        value = int(value)
        if field == "duration" and value <= 0:
            await message.answer("Тривалість має бути більше 0. Ще раз:")
            return

    await db.update_service_field(sid, field, value)
    await state.clear()
    s = await db.get_service(sid)
    await message.answer(
        f"✅ Оновлено.\n\n{_service_card(s)}", reply_markup=kb.admin_service_edit_kb(sid)
    )


@router.callback_query(F.data.startswith("adm_srv_del:"))
async def admin_service_delete(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    sid = int(call.data.split(":")[1])
    await db.delete_service(sid)
    services = await db.get_services(only_active=True)
    await call.message.edit_text(
        "🗑 Послугу видалено.\n\n💅 <b>Послуги</b>:",
        reply_markup=kb.admin_services_kb(services),
    )
    await call.answer("Видалено")


# --- додавання послуги ---
@router.callback_query(F.data == "adm_srv_add")
async def admin_service_add(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.set_state(AdminServiceFSM.add_name)
    await call.message.edit_text("Додавання послуги.\nВведіть <b>назву</b>:")
    await call.answer()


@router.message(AdminServiceFSM.add_name, F.text)
async def add_service_name(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.update_data(new_name=message.text.strip())
    await state.set_state(AdminServiceFSM.add_category)
    await message.answer("Введіть <b>категорію</b> (або «-» щоб пропустити):")


@router.message(AdminServiceFSM.add_category, F.text)
async def add_service_category(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    cat = message.text.strip()
    await state.update_data(new_category="" if cat == "-" else cat)
    await state.set_state(AdminServiceFSM.add_price)
    await message.answer("Введіть <b>ціну</b> числом (0 — «ціна уточнюється»):")


@router.message(AdminServiceFSM.add_price, F.text)
async def add_service_price(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    if not message.text.strip().isdigit():
        await message.answer("Потрібне число. Введіть ціну ще раз:")
        return
    await state.update_data(new_price=int(message.text.strip()))
    await state.set_state(AdminServiceFSM.add_duration)
    await message.answer("Введіть <b>тривалість</b> у хвилинах (число):")


@router.message(AdminServiceFSM.add_duration, F.text)
async def add_service_duration(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    val = message.text.strip()
    if not val.isdigit() or int(val) <= 0:
        await message.answer("Потрібне додатне число. Введіть тривалість ще раз:")
        return
    data = await state.get_data()
    sid = await db.add_service(
        name=data["new_name"],
        price=data["new_price"],
        duration=int(val),
        category=data.get("new_category", ""),
    )
    await state.clear()
    await message.answer(
        "✅ Послугу додано.\n\n"
        "⚠️ Не забудьте призначити її майстрам: «Майстри» → обрати майстра → «Послуги майстра».",
    )
    s = await db.get_service(sid)
    await message.answer(
        f"💅 <b>{esc(s['name'])}</b> — {fmt_price(s['price'])}, {s['duration']} хв",
        reply_markup=kb.admin_service_edit_kb(sid),
    )
