"""FSM-стани для сценаріїв бота."""
from aiogram.fsm.state import State, StatesGroup


class BookingFSM(StatesGroup):
    choosing_master = State()
    choosing_service = State()
    choosing_date = State()
    choosing_slot = State()
    entering_name = State()
    entering_phone = State()
    confirming = State()


class AdminServiceFSM(StatesGroup):
    add_name = State()
    add_category = State()
    add_price = State()
    add_duration = State()
    edit_value = State()  # значення редагованого поля


class AdminMasterFSM(StatesGroup):
    add_name = State()


class AdminScheduleFSM(StatesGroup):
    edit_value = State()


class AdminMasterDayFSM(StatesGroup):
    edit_value = State()  # редагування годин конкретного дня майстра


class AdminBroadcastFSM(StatesGroup):
    waiting_text = State()
