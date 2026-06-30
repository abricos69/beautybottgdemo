# CLAUDE.md

Telegram-бот запису до салону краси. UI — **українською**. Заявки приходять адміну в ЛС.

## Стек і запуск
- Python 3.14, **aiogram 3.29**, SQLite (aiosqlite), APScheduler. Залежності в `.venv`.
- Запуск: `.venv\Scripts\python.exe bot.py` (потрібен `.env` з `BOT_TOKEN`, `ADMIN_IDS`).
- Перевірка без токена: `.venv\Scripts\python.exe -m compileall -q app bot.py`.
  Прогін логіки — smoke-скрипти задають env (`DB_PATH`/`BOT_TOKEN`/`ADMIN_IDS`) і викликають `app.db.init_db()`.
- На Windows-консолі вивід форсується в UTF-8 (у `bot.py`), інакше кирилиця в логах падає.

## Архітектура (пакет `app/`, кожен модуль ≤ ~200 рядків)
- `config.py` `states.py` `utils.py` (`esc`)
- `db/` — слой даних: `base` (підключення, схема, `init_db`), `settings` `masters` `schedule` `services` `users` `bookings` `seed`. `__init__` реекспортує все → у коді `db.xxx`.
- `core/` — логіка: `slots` (вільні слоти + форматування + `WEEKDAYS_UA`/`MONTHS_UA`), `notifications`, `scheduler` (нагадування), `exporter` (CSV/Google Sheets).
- `keyboards/` — `common` `booking` `admin`; `__init__` реекспортує → `kb.xxx`.
- `handlers/` — `user/{common, account, booking/{steps,finish,helpers}}`, `admin/{menu,services,masters,schedule,bookings,broadcast,stats,export}`. `setup_routers(dp)` в `handlers/__init__`.

## Конвенції
- **Рядки UI — інлайн українською** в модулях (окремого i18n немає).
- **`esc()` (app.utils) обов'язково** на будь-який користувацький ввід (ім'я/телефон) у HTML-повідомленнях — інакше Telegram 400.
- Порядок роутерів важливий: **адмінські першими** (вхід в адмінку + скидання командами мають пріоритет), у юзера **`common` останній** (містить fallback `StateFilter(None)`).
- Сповіщення адміну йдуть ТІЛЬКИ через `core.notifications.notify_admins` (єдиний вимикач: кнопка в адмінці або `ADMIN_NOTIFY` у .env).
- Час зберігається як локальний рядок `'YYYY-MM-DD HH:MM'`, TZ = `Europe/Kyiv`.

## Інваріанти бізнес-логіки
- 1 активний запис на користувача в день (`user_has_booking_on_date`).
- Слот вільний, якщо вся тривалість послуги вміщується і не перетинає інші записи (`is_slot_available`); прайс-вартість слотів — `get_free_slots`.
- У кожного майстра свій графік по днях тижня + вихідні (`master_schedule`); нові майстри отримують графік за замовчуванням, старі БД — через `backfill_schedules` в `init_db`.
- Видалення майстра/послуги = `active=0` (історія не втрачається).

## Чого не робити
- Не додавати залежності з жорсткими пінами під стару версію — під Python 3.14 немає колес (тому в requirements актуальні версії).
- Не обходити `notify_admins` прямим `bot.send_message` адміну.
- Google Sheets — опціонально (lazy import gspread); не додавати в requirements.
