"""Слой доступу до даних. Реекспорт публічних функцій для зручного `db.xxx`."""
from .base import (
    get_db,
    close_db,
    init_db,
    SCHEMA,
    reset_demo_session,
    cleanup_demo_sessions,
)
from .settings import (
    ensure_setting,
    get_setting,
    set_setting,
    is_admin_notify_on,
)
from .masters import (
    get_masters,
    get_master,
    add_master,
    delete_master,
    get_master_services,
    master_has_service,
    link_service,
    unlink_service,
)
from .schedule import (
    ensure_master_schedule,
    backfill_schedules,
    get_master_schedule,
    get_master_day_schedule,
    set_master_day,
)
from .services import (
    get_services,
    get_service,
    add_service,
    update_service_field,
    delete_service,
)
from .users import get_user, get_all_user_ids, upsert_user
from .bookings import (
    get_bookings_by_master_date,
    user_has_booking_on_date,
    create_booking,
    get_user_bookings,
    get_booking,
    cancel_booking,
    get_upcoming_bookings,
    get_active_future_bookings,
    mark_reminded,
    get_active_bookings_full,
    get_bookings_in_range,
)

__all__ = [
    "get_db", "close_db", "init_db", "SCHEMA",
    "reset_demo_session", "cleanup_demo_sessions",
    "ensure_setting", "get_setting", "set_setting", "is_admin_notify_on",
    "get_masters", "get_master", "add_master", "delete_master",
    "get_master_services", "master_has_service", "link_service", "unlink_service",
    "ensure_master_schedule", "backfill_schedules", "get_master_schedule",
    "get_master_day_schedule", "set_master_day",
    "get_services", "get_service", "add_service", "update_service_field",
    "delete_service",
    "get_user", "get_all_user_ids", "upsert_user",
    "get_bookings_by_master_date", "user_has_booking_on_date", "create_booking",
    "get_user_bookings", "get_booking", "cancel_booking", "get_upcoming_bookings",
    "get_active_future_bookings", "mark_reminded", "get_active_bookings_full",
    "get_bookings_in_range",
]
