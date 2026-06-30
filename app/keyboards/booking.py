"""Клавіатури сценарію запису."""
from datetime import date, timedelta

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.config import BOOKING_DAYS_AHEAD
from app.core.slots import fmt_price, fmt_date_human


def masters_kb(masters) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for m in masters:
        kb.button(text=m["name"], callback_data=f"bk_master:{m['id']}")
    kb.button(text="« Скасувати", callback_data="bk_cancel")
    kb.adjust(1)
    return kb.as_markup()


def services_kb(services) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in services:
        kb.button(
            text=f"{s['name']} — {fmt_price(s['price'])}",
            callback_data=f"bk_service:{s['id']}",
        )
    kb.button(text="« Назад", callback_data="bk_back_master")
    kb.adjust(1)
    return kb.as_markup()


def dates_kb(start: date | None = None) -> InlineKeyboardMarkup:
    start = start or date.today()
    kb = InlineKeyboardBuilder()
    for i in range(BOOKING_DAYS_AHEAD):
        d = start + timedelta(days=i)
        kb.button(text=fmt_date_human(d), callback_data=f"bk_date:{d.isoformat()}")
    kb.button(text="« Назад", callback_data="bk_back_service")
    kb.adjust(2)
    return kb.as_markup()


def slots_kb(slots: list[str]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in slots:
        kb.button(text=s, callback_data=f"bk_slot:{s}")
    kb.button(text="« Назад", callback_data="bk_back_date")
    kb.adjust(4)
    return kb.as_markup()


def confirm_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Підтвердити запис", callback_data="bk_confirm")
    kb.button(text="« Змінити час", callback_data="bk_back_slot")
    kb.button(text="❌ Скасувати", callback_data="bk_cancel")
    kb.adjust(1)
    return kb.as_markup()


def my_bookings_kb(bookings) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for b in bookings:
        kb.button(
            text=f"❌ Скасувати #{b['id']}",
            callback_data=f"bk_user_cancel:{b['id']}",
        )
    kb.adjust(1)
    return kb.as_markup()
