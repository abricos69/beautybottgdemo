# Деплой на Google Cloud (Always Free, 24/7)

Бот працює на **long polling** і зберігає дані в SQLite-файлі. На звичайній VM
весь диск постійний, тож `salon.db` переживає перезапуски без додаткових налаштувань.

Стартуємо з **чистою БД** — при першому запуску `init_db()` сам наповнить її
українськими послугами та майстрами (`seed_if_empty`) і графіками (`backfill_schedules`).

---

## 0. Що має бути напохваті
- Токен бота від **@BotFather** → `BOT_TOKEN`.
- Твій Telegram user id (напр. через @userinfobot) → `ADMIN_IDS`.

---

## 1. Створити VM (Always Free)

Console → **Compute Engine → VM instances → Create instance**. Критично для безкоштовності:

| Параметр | Значення |
|---|---|
| Machine type | **e2-micro** (НЕ e2-small!) |
| Region | **us-west1**, **us-central1** або **us-east1** (тільки ці) |
| Boot disk | Ubuntu **24.04 LTS**, Standard persistent disk, 10–30 GB |
| Firewall | НЕ потрібно вмикати HTTP/HTTPS — polling робить лише вихідні з'єднання |

> ⚠️ Інший тип машини або регіон → піде білінг. e2-micro у цих 3 регіонах = $0.

Натисни **Create**, потім **SSH** навпроти інстансу (відкриється термінал у браузері).

---

## 2. Підготувати систему

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
python3 --version   # Ubuntu 24.04 → 3.12, цього достатньо
```

---

## 3. Залити код

Варіант A — через git (якщо заведеш репозиторій):
```bash
cd ~
git clone <URL_ТВОГО_РЕПО> BeautyBOTdemo
```

Варіант B — без git, скопіювати з локальної машини (з Windows, у PowerShell проєкту).
Спочатку постав `gcloud` CLI, тоді:
```powershell
# НЕ копіюй .venv, salon.db, *.bak — лише код
gcloud compute scp --recurse `
  app bot.py requirements.txt .env.example services.txt README.md CLAUDE.md deploy `
  USERNAME@ІМ'Я_ІНСТАНСУ:~/BeautyBOTdemo --zone=ЗОНА
```

> Чисту БД НЕ копіюємо — бот створить її сам.

---

## 4. venv + залежності

```bash
cd ~/BeautyBOTdemo
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
```

---

## 5. Налаштувати .env

```bash
cd ~/BeautyBOTdemo
cp .env.example .env
nano .env
```
Заповни мінімум:
```
BOT_TOKEN=123456:ABC...        # від BotFather
ADMIN_IDS=1085149317           # твій id (кілька — через кому)
TIMEZONE=Europe/Kyiv
```
`DB_PATH` можна не чіпати — за замовчуванням `salon.db` у папці проєкту (диск постійний).
Збережи: `Ctrl+O`, `Enter`, `Ctrl+X`.

---

## 6. Перший запуск вручну (перевірка)

```bash
cd ~/BeautyBOTdemo
.venv/bin/python bot.py
```
Маєш побачити «База даних готова», «Планувальник… запущено», «Бот запускається (polling)».
Напиши боту `/start` у Telegram. Якщо все ок — `Ctrl+C` і йдемо в автозапуск.

---

## 7. systemd — щоб працював 24/7 і сам перезапускався

```bash
# у файлі deploy/beautybot.service заміни USERNAME на свого користувача:
sed -i "s/USERNAME/$USER/g" ~/BeautyBOTdemo/deploy/beautybot.service

sudo cp ~/BeautyBOTdemo/deploy/beautybot.service /etc/systemd/system/beautybot.service
sudo systemctl daemon-reload
sudo systemctl enable beautybot      # автозапуск при перезавантаженні VM
sudo systemctl start beautybot
sudo systemctl status beautybot      # має бути active (running)
```

---

## 8. Логи й керування

```bash
journalctl -u beautybot -f        # живі логи
sudo systemctl restart beautybot  # перезапуск (напр. після оновлення коду)
sudo systemctl stop beautybot     # зупинити
```

Оновлення коду: залив нові файли → `sudo systemctl restart beautybot`.

---

## Демо-режим (публічна тест-версія)

Щоб той самий бот працював як **демо**, де адмін-панель відкрита КОЖНОМУ, а в
кожного користувача — своя ізольована пісочниця (зміни не впливають на інших і
автоматично чистяться), у `.env` додай:

```
DEMO_MODE=true
```

Решта демо-параметрів мають значення за замовчуванням (можна не чіпати):
```
DEMO_DB_DIR=demo_sessions        # тека з пісочницями користувачів
DEMO_TTL_MINUTES=120             # видаляти пісочницю після N хв неактивності
DEMO_CLEANUP_EVERY_MINUTES=15    # як часто прибирати застарілі
```

Після зміни `.env` — `sudo systemctl restart beautybot`.

Особливості демо:
- `ADMIN_IDS` у демо не обов'язковий — адмінка доступна всім.
- Заявки «адміну» приходять самому користувачу (він і є «адмін» своєї пісочниці).
- Нагадування за 24/2 год вимкнені (натомість працює прибирання пісочниць).
- Користувач може очистити свою пісочницю командою `/reset`.
- `salon.db` у демо не використовується; дані лежать у `demo_sessions/` (gitignored).

Повернути в звичайний режим: `DEMO_MODE=false` (або прибрати рядок) + restart.

---

## Поширені граблі
- **409 Conflict** у логах — десь паралельно запущений другий polling (локально/на іншій VM). Один інстанс на токен.
- **Бот мовчить** — перевір `BOT_TOKEN` у `.env` і `journalctl -u beautybot -f`.
- **Пішов білінг** — машина не e2-micro або регіон не з трьох дозволених.
- **Заявки не приходять адміну** — порожній/неправильний `ADMIN_IDS`.
