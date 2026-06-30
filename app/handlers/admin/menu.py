"""Вхід в адмінку, скидання командами, назад/вихід, перемикач сповіщень."""
from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app import db
from app import keyboards as kb
from app.config import ADMIN_IDS, is_admin

router = Router()


@router.message(F.text == "⚙️ Адмін-панель")
async def admin_entry(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    await message.answer("⚙️ <b>Адмін-панель</b>", reply_markup=kb.admin_menu())


# Пріоритетне скидання: щоб команди працювали навіть посеред вводу в адмінці
# (інакше FSM-обробники приймуть «/cancel» і «/start» як звичайний текст).
# Спрацьовує ТІЛЬКИ коли адмін у сценарії (state != None).
@router.message(
    Command(commands=["cancel", "start"]),
    ~StateFilter(None),
    F.from_user.id.in_(set(ADMIN_IDS)),
)
async def admin_command_reset(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Дію в адмінці скасовано.")
    await message.answer("⚙️ <b>Адмін-панель</b>", reply_markup=kb.admin_menu())


@router.callback_query(F.data == "adm_back")
async def admin_back(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    await call.message.edit_text("⚙️ <b>Адмін-панель</b>", reply_markup=kb.admin_menu())
    await call.answer()


@router.callback_query(F.data == "adm_exit")
async def admin_exit(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    await call.message.delete()
    await call.message.answer(
        "Головне меню 👇", reply_markup=kb.main_menu(is_admin=True)
    )
    await call.answer()


@router.callback_query(F.data == "adm_notify_toggle")
async def toggle_notify(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    new_value = "0" if await db.is_admin_notify_on() else "1"
    await db.set_setting("admin_notify", new_value)
    status = "УВІМКнено ✅" if new_value == "1" else "ВИМКнено ⛔"
    await call.answer(f"Сповіщення адмінам: {status}", show_alert=True)
    await call.message.edit_text(
        f"⚙️ <b>Адмін-панель</b>\n\n🔔 Сповіщення адмінам зараз: <b>{status}</b>",
        reply_markup=kb.admin_menu(),
    )
