"""Адмінка: розсилка повідомлень клієнтам."""
import asyncio

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app import db
from app import keyboards as kb
from app.config import is_admin
from app.states import AdminBroadcastFSM

router = Router()


@router.callback_query(F.data == "adm_broadcast")
async def admin_broadcast(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    count = len(await db.get_all_user_ids())
    await state.set_state(AdminBroadcastFSM.waiting_text)
    await call.message.edit_text(
        f"📣 <b>Розсилка</b>\nОтримувачів: {count}\n\n"
        f"Надішліть текст повідомлення, яке розіслати клієнтам.\n"
        f"Можна використовувати HTML-розмітку (&lt;b&gt;, &lt;i&gt;).\n"
        f"Для скасування — /cancel.",
    )
    await call.answer()


@router.message(AdminBroadcastFSM.waiting_text, F.text)
async def admin_broadcast_text(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.update_data(bcast_text=message.html_text)
    count = len(await db.get_all_user_ids())
    await message.answer(
        f"Попередній перегляд повідомлення для <b>{count}</b> клієнтів:\n"
        f"━━━━━━━━━━━━━━\n{message.html_text}\n━━━━━━━━━━━━━━\nНадіслати?",
        reply_markup=kb.broadcast_confirm_kb(),
    )


@router.callback_query(AdminBroadcastFSM.waiting_text, F.data == "adm_bcast_send")
async def admin_broadcast_send(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    data = await state.get_data()
    text = data.get("bcast_text", "")
    await state.clear()
    user_ids = await db.get_all_user_ids()
    await call.message.edit_text(f"Надсилаю… (0/{len(user_ids)})")

    sent, failed = 0, 0
    for i, uid in enumerate(user_ids, 1):
        try:
            await call.bot.send_message(uid, text)
            sent += 1
        except Exception:  # noqa: BLE001
            failed += 1
        if i % 25 == 0:
            try:
                await call.message.edit_text(f"Надсилаю… ({i}/{len(user_ids)})")
            except Exception:  # noqa: BLE001
                pass
        await asyncio.sleep(0.05)  # бережемо ліміти Telegram

    await call.message.edit_text(
        f"✅ Розсилку завершено.\nНадіслано: {sent}\nНе доставлено: {failed}",
        reply_markup=kb.back_to_admin_kb(),
    )
    await call.answer()
