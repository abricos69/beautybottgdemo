"""Клавіатури адмін-панелі."""
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.core.slots import WEEKDAYS_UA


def admin_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="💅 Послуги", callback_data="adm_services")
    kb.button(text="👩‍🎨 Майстри", callback_data="adm_masters")
    kb.button(text="🕒 Години/слот", callback_data="adm_schedule")
    kb.button(text="📖 Записи", callback_data="adm_bookings")
    kb.button(text="📊 Статистика", callback_data="adm_stats")
    kb.button(text="📣 Розсилка", callback_data="adm_broadcast")
    kb.button(text="📤 Експорт", callback_data="adm_export")
    kb.button(text="🔔 Сповіщення", callback_data="adm_notify_toggle")
    kb.button(text="« Вийти в головне меню", callback_data="adm_exit")
    kb.adjust(2, 2, 2, 2, 1)
    return kb.as_markup()


def back_to_admin_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="« В адмін-панель", callback_data="adm_back")
    return kb.as_markup()


# ------------------------------------------------------------------- послуги --
def admin_services_kb(services) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in services:
        kb.button(text=f"✏️ {s['name']}", callback_data=f"adm_srv:{s['id']}")
    kb.button(text="➕ Додати послугу", callback_data="adm_srv_add")
    kb.button(text="« Назад", callback_data="adm_back")
    kb.adjust(1)
    return kb.as_markup()


def admin_service_edit_kb(service_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="Назва", callback_data=f"adm_srv_edit:name:{service_id}")
    kb.button(text="Ціна", callback_data=f"adm_srv_edit:price:{service_id}")
    kb.button(text="Тривалість", callback_data=f"adm_srv_edit:duration:{service_id}")
    kb.button(text="Категорія", callback_data=f"adm_srv_edit:category:{service_id}")
    kb.button(text="Опис", callback_data=f"adm_srv_edit:description:{service_id}")
    kb.button(text="🗑 Видалити послугу", callback_data=f"adm_srv_del:{service_id}")
    kb.button(text="« До послуг", callback_data="adm_services")
    kb.adjust(2)
    return kb.as_markup()


# ------------------------------------------------------------------- майстри --
def admin_masters_kb(masters) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for m in masters:
        kb.button(text=f"👤 {m['name']}", callback_data=f"adm_mst:{m['id']}")
    kb.button(text="➕ Додати майстра", callback_data="adm_mst_add")
    kb.button(text="« Назад", callback_data="adm_back")
    kb.adjust(1)
    return kb.as_markup()


def admin_master_edit_kb(master_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🧩 Послуги майстра", callback_data=f"adm_mst_srv:{master_id}")
    kb.button(text="🗓 Графік роботи", callback_data=f"adm_mst_sched:{master_id}")
    kb.button(text="🗑 Видалити майстра", callback_data=f"adm_mst_del:{master_id}")
    kb.button(text="« До майстрів", callback_data="adm_masters")
    kb.adjust(1)
    return kb.as_markup()


def admin_master_services_kb(master_id: int, services, linked_ids: set[int]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in services:
        mark = "✅" if s["id"] in linked_ids else "⬜"
        kb.button(
            text=f"{mark} {s['name']}",
            callback_data=f"adm_mst_toggle:{master_id}:{s['id']}",
        )
    kb.button(text="« До майстра", callback_data=f"adm_mst:{master_id}")
    kb.adjust(1)
    return kb.as_markup()


# --------------------------------------------------------- графік майстра ----
def master_schedule_kb(master_id: int, schedule) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    by_wd = {row["weekday"]: row for row in schedule}
    for wd in range(7):
        row = by_wd.get(wd)
        if row and row["is_working"]:
            label = f"{WEEKDAYS_UA[wd]}: {row['work_start']}–{row['work_end']}"
        else:
            label = f"{WEEKDAYS_UA[wd]}: вихідний"
        kb.button(text=label, callback_data=f"adm_mst_day:{master_id}:{wd}")
    kb.button(text="« До майстра", callback_data=f"adm_mst:{master_id}")
    kb.adjust(1)
    return kb.as_markup()


def master_day_kb(master_id: int, weekday: int, is_working: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if is_working:
        kb.button(text="🚫 Зробити вихідним", callback_data=f"adm_mst_dtog:{master_id}:{weekday}")
        kb.button(text="🕘 Змінити початок", callback_data=f"adm_mst_dstart:{master_id}:{weekday}")
        kb.button(text="🕗 Змінити кінець", callback_data=f"adm_mst_dend:{master_id}:{weekday}")
    else:
        kb.button(text="✅ Зробити робочим", callback_data=f"adm_mst_dtog:{master_id}:{weekday}")
    kb.button(text="« До графіка", callback_data=f"adm_mst_sched:{master_id}")
    kb.adjust(1)
    return kb.as_markup()


# --------------------------------------------------- загальні години/слот ----
def admin_schedule_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="Початок робочого дня", callback_data="adm_sch_edit:work_start")
    kb.button(text="Кінець робочого дня", callback_data="adm_sch_edit:work_end")
    kb.button(text="Довжина слота (хв)", callback_data="adm_sch_edit:slot_minutes")
    kb.button(text="« Назад", callback_data="adm_back")
    kb.adjust(1)
    return kb.as_markup()


# -------------------------------------------------------------------- записи --
def admin_bookings_kb(bookings) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for b in bookings:
        kb.button(
            text=f"❌ Скасувати #{b['id']}",
            callback_data=f"adm_bk_cancel:{b['id']}",
        )
    kb.button(text="« Назад", callback_data="adm_back")
    kb.adjust(2)
    return kb.as_markup()


# ------------------------------------------------------ розсилка / стат / експорт
def broadcast_confirm_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Надіслати всім", callback_data="adm_bcast_send")
    kb.button(text="« Скасувати", callback_data="adm_back")
    kb.adjust(1)
    return kb.as_markup()


def stats_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="Сьогодні", callback_data="adm_stats_p:today")
    kb.button(text="Тиждень", callback_data="adm_stats_p:week")
    kb.button(text="Місяць", callback_data="adm_stats_p:month")
    kb.button(text="За майстрами (місяць)", callback_data="adm_stats_p:masters")
    kb.button(text="« Назад", callback_data="adm_back")
    kb.adjust(3, 1, 1)
    return kb.as_markup()


def export_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📄 Записи → CSV", callback_data="adm_exp:bookings_csv")
    kb.button(text="📈 Статистика → CSV", callback_data="adm_exp:stats_csv")
    kb.button(text="📊 Записи → Google Sheets", callback_data="adm_exp:bookings_gs")
    kb.button(text="« Назад", callback_data="adm_back")
    kb.adjust(1)
    return kb.as_markup()
