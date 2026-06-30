"""Адмінка: статистика записів."""
import calendar
from datetime import date, timedelta

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from app import db
from app import keyboards as kb
from app.config import CURRENCY, is_admin
from app.core.slots import now_local
from app.utils import esc

router = Router()


def period_range(period: str) -> tuple[date, date, str]:
    """Повертає (дата_від, дата_до, назва) для періоду. Спільне для статистики й експорту."""
    today = now_local().date()
    if period == "today":
        return today, today, "Сьогодні"
    if period == "week":
        monday = today - timedelta(days=today.weekday())
        return monday, monday + timedelta(days=6), "Цей тиждень"
    first = today.replace(day=1)
    last = today.replace(day=calendar.monthrange(today.year, today.month)[1])
    return first, last, "Цей місяць"


@router.callback_query(F.data == "adm_stats")
async def admin_stats(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    await call.message.edit_text(
        "📊 <b>Статистика записів</b>\nОберіть період:", reply_markup=kb.stats_kb()
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm_stats_p:"))
async def admin_stats_period(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    period = call.data.split(":")[1]
    date_from, date_to, title = period_range(period)
    rows = await db.get_bookings_in_range(date_from.isoformat(), date_to.isoformat())

    total = len(rows)
    revenue = sum(r["price"] or 0 for r in rows)

    if period == "masters":
        by_master: dict[str, list[int]] = {}
        for r in rows:
            agg = by_master.setdefault(r["master_name"], [0, 0])
            agg[0] += 1
            agg[1] += r["price"] or 0
        lines = [f"📊 <b>За майстрами — {title.lower()}</b>\n"]
        if not by_master:
            lines.append("Записів немає.")
        for name, (cnt, rev) in sorted(by_master.items(), key=lambda x: -x[1][0]):
            lines.append(f"👩‍🎨 {esc(name)}: {cnt} зап. · {rev} {CURRENCY}")
        lines.append(f"\nРазом: {total} зап. · {revenue} {CURRENCY}")
    else:
        by_service: dict[str, int] = {}
        for r in rows:
            by_service[r["service_name"]] = by_service.get(r["service_name"], 0) + 1
        lines = [
            f"📊 <b>{title}</b>",
            f"({date_from.strftime('%d.%m')}–{date_to.strftime('%d.%m')})\n",
            f"Записів: <b>{total}</b>",
            f"Виручка (за прайсом): <b>{revenue} {CURRENCY}</b>\n",
        ]
        if by_service:
            lines.append("Популярні послуги:")
            for name, cnt in sorted(by_service.items(), key=lambda x: -x[1])[:5]:
                lines.append(f"• {esc(name)} — {cnt}")

    await call.message.edit_text("\n".join(lines), reply_markup=kb.stats_kb())
    await call.answer()
