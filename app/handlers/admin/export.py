"""Адмінка: експорт записів і статистики (CSV / Google Sheets)."""
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery

from app import db
from app import keyboards as kb
from app.config import CURRENCY, is_admin
from app.core import exporter
from app.handlers.admin.stats import period_range

router = Router()


@router.callback_query(F.data == "adm_export")
async def admin_export(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    note = "" if exporter.google_sheets_configured() else (
        "\n\nℹ️ Google Sheets не налаштовано — при виборі покажу, як налаштувати."
    )
    await call.message.edit_text(
        f"📤 <b>Експорт</b>\nОберіть, що вивантажити:{note}",
        reply_markup=kb.export_kb(),
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm_exp:"))
async def admin_export_do(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    what = call.data.split(":")[1]
    await call.answer("Готую…")

    if what == "bookings_csv":
        rows = await db.get_active_bookings_full(upcoming_only=True)
        if not rows:
            await call.message.answer("Актуальних записів немає.")
            return
        data = exporter.build_bookings_csv(rows)
        await call.message.answer_document(
            BufferedInputFile(data, filename="bookings.csv"),
            caption=f"📄 Актуальних записів: {len(rows)}",
        )

    elif what == "stats_csv":
        sections = []
        for period in ("today", "week", "month"):
            d_from, d_to, title = period_range(period)
            rows = await db.get_bookings_in_range(d_from.isoformat(), d_to.isoformat())
            revenue = sum(r["price"] or 0 for r in rows)
            sections.append((
                f"{title} ({d_from.isoformat()}..{d_to.isoformat()})",
                [["Записів", len(rows)], [f"Виручка ({CURRENCY})", revenue]],
            ))
        d_from, d_to, _ = period_range("month")
        rows = await db.get_bookings_in_range(d_from.isoformat(), d_to.isoformat())
        by_master: dict[str, list[int]] = {}
        for r in rows:
            agg = by_master.setdefault(r["master_name"], [0, 0])
            agg[0] += 1
            agg[1] += r["price"] or 0
        master_table = [["Майстер", "Записів", f"Виручка ({CURRENCY})"]]
        for name, (cnt, rev) in sorted(by_master.items(), key=lambda x: -x[1][0]):
            master_table.append([name, cnt, rev])
        sections.append(("За майстрами (місяць)", master_table))
        data = exporter.build_stats_csv(sections)
        await call.message.answer_document(
            BufferedInputFile(data, filename="statistics.csv"),
            caption="📈 Статистика (сьогодні / тиждень / місяць / за майстрами)",
        )

    elif what == "bookings_gs":
        rows = await db.get_active_bookings_full(upcoming_only=True)
        _ok, msg = exporter.push_bookings_to_sheets(rows)
        await call.message.answer(msg)
