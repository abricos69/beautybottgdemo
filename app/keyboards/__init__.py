"""Клавіатури. Реекспорт для зручного `from app import keyboards as kb`."""
from .common import main_menu, contact_request_kb, remove_kb
from .booking import (
    masters_kb,
    services_kb,
    dates_kb,
    slots_kb,
    confirm_kb,
    my_bookings_kb,
)
from .admin import (
    admin_menu,
    back_to_admin_kb,
    admin_services_kb,
    admin_service_edit_kb,
    admin_masters_kb,
    admin_master_edit_kb,
    admin_master_services_kb,
    master_schedule_kb,
    master_day_kb,
    admin_schedule_kb,
    admin_bookings_kb,
    broadcast_confirm_kb,
    stats_kb,
    export_kb,
)

__all__ = [
    "main_menu", "contact_request_kb", "remove_kb",
    "masters_kb", "services_kb", "dates_kb", "slots_kb", "confirm_kb",
    "my_bookings_kb",
    "admin_menu", "back_to_admin_kb", "admin_services_kb", "admin_service_edit_kb",
    "admin_masters_kb", "admin_master_edit_kb", "admin_master_services_kb",
    "master_schedule_kb", "master_day_kb", "admin_schedule_kb", "admin_bookings_kb",
    "broadcast_confirm_kb", "stats_kb", "export_kb",
]
