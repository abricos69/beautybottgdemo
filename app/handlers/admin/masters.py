"""Адмінка: керування майстрами та їхніми послугами."""
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app import db
from app import keyboards as kb
from app.config import is_admin
from app.utils import esc
from app.states import AdminMasterFSM

router = Router()


@router.callback_query(F.data == "adm_masters")
async def admin_masters(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    masters = await db.get_masters(only_active=True)
    await call.message.edit_text(
        "👩‍🎨 <b>Майстри</b>:", reply_markup=kb.admin_masters_kb(masters)
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm_mst:"))
async def admin_master_detail(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    mid = int(call.data.split(":")[1])
    m = await db.get_master(mid)
    if not m:
        await call.answer("Майстра не знайдено.", show_alert=True)
        return
    services = await db.get_master_services(mid, only_active=True)
    srv_list = "\n".join(f"• {esc(s['name'])}" for s in services) or "— послуги не призначені"
    await call.message.edit_text(
        f"👤 <b>{esc(m['name'])}</b>\n\nПослуги:\n{srv_list}",
        reply_markup=kb.admin_master_edit_kb(mid),
    )
    await call.answer()


@router.callback_query(F.data == "adm_mst_add")
async def admin_master_add(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.set_state(AdminMasterFSM.add_name)
    await call.message.edit_text("Введіть <b>ім'я майстра</b>:")
    await call.answer()


@router.message(AdminMasterFSM.add_name, F.text)
async def add_master_name(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    mid = await db.add_master(message.text.strip())
    await state.clear()
    await message.answer(
        "✅ Майстра додано. Тепер призначте йому послуги:",
        reply_markup=kb.admin_master_edit_kb(mid),
    )


@router.callback_query(F.data.startswith("adm_mst_del:"))
async def admin_master_delete(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    mid = int(call.data.split(":")[1])
    await db.delete_master(mid)
    masters = await db.get_masters(only_active=True)
    await call.message.edit_text(
        "🗑 Майстра видалено.\n\n👩‍🎨 <b>Майстри</b>:",
        reply_markup=kb.admin_masters_kb(masters),
    )
    await call.answer("Видалено")


@router.callback_query(F.data.startswith("adm_mst_srv:"))
async def admin_master_services(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    mid = int(call.data.split(":")[1])
    services = await db.get_services(only_active=True)
    linked = await db.get_master_services(mid, only_active=True)
    linked_ids = {s["id"] for s in linked}
    await call.message.edit_text(
        "Відмітьте послуги, які робить майстер (натискання перемикає):",
        reply_markup=kb.admin_master_services_kb(mid, services, linked_ids),
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm_mst_toggle:"))
async def admin_master_toggle_service(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    _, mid, sid = call.data.split(":")
    mid, sid = int(mid), int(sid)
    if await db.master_has_service(mid, sid):
        await db.unlink_service(mid, sid)
    else:
        await db.link_service(mid, sid)
    services = await db.get_services(only_active=True)
    linked = await db.get_master_services(mid, only_active=True)
    linked_ids = {s["id"] for s in linked}
    await call.message.edit_reply_markup(
        reply_markup=kb.admin_master_services_kb(mid, services, linked_ids)
    )
    await call.answer()
