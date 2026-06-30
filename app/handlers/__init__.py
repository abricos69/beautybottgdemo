"""Реєстрація всіх роутерів у диспетчері."""
from aiogram import Dispatcher

from .admin import menu, services, masters, schedule, bookings, broadcast, stats, export
from .user import common, account
from .user.booking import steps as booking_steps, finish as booking_finish

# Порядок важливий:
#  - адмінські роутери йдуть ПЕРШИМИ (вхід в адмінку та скидання командами
#    мають пріоритет над користувацькими хендлерами);
#  - у користувача common ОСТАННІЙ, бо містить fallback-перехоплювач.
_ADMIN_ROUTERS = (menu, services, masters, schedule, bookings, broadcast, stats, export)
_USER_ROUTERS = (booking_steps, booking_finish, account, common)


def setup_routers(dp: Dispatcher) -> None:
    for module in _ADMIN_ROUTERS:
        dp.include_router(module.router)
    for module in _USER_ROUTERS:
        dp.include_router(module.router)
