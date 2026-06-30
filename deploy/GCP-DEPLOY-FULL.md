# Деплой на Google Cloud Always Free — полное руководство

Личная шпаргалка по деплою Telegram-проектов на бесплатную GCP VM.
Покрывает два сценария:
- **Бот (long polling)** — что уже сделано с BeautyBOTdemo. Нужен только исходящий трафик.
- **Mini App / веб-приложение** — НОВОЕ. Нужен публичный HTTPS-адрес (домен + сертификат).

---

## ⚠️ Главное про «бесплатно»

**Бесплатна именно ВМ** `e2-micro` (1 шт./мес) в регионах `us-west1`, `us-central1`, `us-east1`
+ 30 ГБ Standard-диска + 1 ГБ egress/мес. Всё остальное может стоить денег:

| Что | Стоимость | Как не попасть |
|---|---|---|
| e2-micro (правильный регион) | $0 (Always Free) | строго e2-micro + один из 3 регионов |
| Standard диск ≤30 ГБ | $0 | не брать Balanced/SSD, не больше 30 ГБ |
| Снапшоты/бэкапы | платно | «No backups» при создании |
| **Внешний IPv4** | ⚠️ ~$3/мес по текущим ценам Google | см. раздел про Mini App — есть варианты без него |
| Исходящий трафик >1 ГБ/мес | платно за превышение | для демо обычно не превышается |

> 🔔 **ОБЯЗАТЕЛЬНО**: Billing → Budgets & alerts → бюджет ~$1–2 с уведомлением на почту.
> Это страховка: если что-то выйдет за бесплатные лимиты — узнаешь сразу.

---

## ЧАСТЬ 1. Создание ВМ (одинаково для любого проекта)

Console → **Compute Engine → VM instances → Create instance**:

1. **Machine configuration**: серия **E2**, тип **`e2-micro`**, регион — один из `us-west1`/`us-central1`/`us-east1`.
2. **OS and storage**: Ubuntu 24.04 LTS или Debian 13; **Disk type → Standard persistent disk**, размер ≤ 30 ГБ.
3. **Data protection**: **No backups**.
4. **Networking** (важно отличие!):
   - **Бот** → ничего не трогаем (порты не нужны).
   - **Mini App** → отметь **Allow HTTP traffic** и **Allow HTTPS traffic** (откроет порты 80/443).
5. **Create** → на странице инстансов жми **SSH** (терминал в браузере).

> Always Free = только ОДНА e2-micro на аккаунт. Несколько сервисов (бот + mini app) на одной
> ВМ — нормально и бесплатно, ограничение только по ресурсам (1 ГБ RAM, см. раздел про swap).

---

## ЧАСТЬ 2. Базовая установка (общий паттерн для любого кода)

```bash
# инструменты
sudo apt update && sudo apt install -y git python3 python3-venv python3-pip

# код с GitHub
git clone https://github.com/USER/REPO.git ~/app
cd ~/app
```

Дальше зависит от стека:
- **Python**: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
- **Node.js**: поставить Node (`curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt install -y nodejs`), затем `npm ci && npm run build`.

### Секреты — НИКОГДА в git

`.env` с токенами держим только на сервере (создаём через `nano .env`), в репозитории — только `.env.example`.
В `.gitignore` обязательно: `.env`, `node_modules/`, `.venv/`, `*.db`.

### Автозапуск через systemd (для любого фонового процесса)

`/etc/systemd/system/myapp.service`:
```ini
[Unit]
Description=My app
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=ВАШ_ЮЗЕР
WorkingDirectory=/home/ВАШ_ЮЗЕР/app
ExecStart=/home/ВАШ_ЮЗЕР/app/.venv/bin/python bot.py   # или: /usr/bin/node server.js
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now myapp
sudo systemctl status myapp        # active (running)
journalctl -u myapp -f             # логи
```

---

## ЧАСТЬ 3. Что ДОПОЛНИТЕЛЬНО нужно для Telegram Mini App

Mini App — это **веб-страница**, которую Telegram открывает внутри себя. Требования Telegram:
- URL обязательно **HTTPS** с **валидным сертификатом** (самоподписанный НЕ годится).
- Значит нужны: **публичный домен** + **TLS-сертификат** + **открытые порты 80/443**.

### Шаг 1. Домен (без него Telegram не примет Mini App)

Варианты от бесплатного к платному:
- **DuckDNS** (бесплатно, рекомендую для старта): зайти на duckdns.org, залогиниться, создать
  поддомен вида `myapp.duckdns.org` и указать внешний IP твоей ВМ. Let's Encrypt с ним работает.
- **Свой домен** (~$1–10/год): купить и в DNS сделать A-запись на IP ВМ.
- **Cloudflare Tunnel** (если домен на Cloudflare): даёт HTTPS БЕЗ открытия портов и БЕЗ внешнего IP
  (туннель наружу). Хорошо обходит плату за IPv4. Сложнее в настройке.

### Шаг 2. Внешний IP

Внешний IPv4 по текущим ценам Google платный (~$3/мес), даже привязанный.
- Можно жить на **эфемерном** IP (даётся по умолчанию), но он меняется при остановке ВМ —
  тогда придётся обновлять A-запись в DuckDNS.
- **Static IP**: VPC network → IP addresses → Reserve (стабильно, но платно).
- **Хочешь $0 за IP** → Cloudflare Tunnel (внешний IP вообще не нужен).
- В любом случае держи бюджетный алерт — этот пункт самый частый источник «копеечных» списаний.

### Шаг 3. Firewall (если не отметил при создании ВМ)

VPC network → Firewall → Create rule: allow `tcp:80,443`, source `0.0.0.0/0`,
target — по тегам `http-server`,`https-server` (повесь эти теги на инстанс).

### Шаг 4. Caddy — авто-HTTPS в одну строку (рекомендую)

Caddy сам получает и продлевает сертификат Let's Encrypt. Установка на Debian/Ubuntu:
```bash
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt install -y caddy
```

`/etc/caddy/Caddyfile`:
```
myapp.duckdns.org {
    # вариант А: отдавать статику собранного фронтенда
    root * /home/USER/app/dist
    file_server

    # вариант Б: проксировать на бэкенд (раскомментируй вместо статики)
    # reverse_proxy localhost:3000
}
```
```bash
sudo systemctl reload caddy
journalctl -u caddy -f      # тут видно, выдался ли сертификат
```
Условия выдачи сертификата: домен указывает на IP ВМ + порты 80/443 открыты и свободны.

### Шаг 5. Зарегистрировать Mini App в Telegram

У @BotFather:
- `/newapp` — привязать веб-приложение к боту и указать URL `https://myapp.duckdns.org`, ИЛИ
- `/setmenubutton` — повесить кнопку-меню, открывающую Mini App, ИЛИ
- в коде бота — кнопка с `web_app=WebAppInfo(url="https://myapp.duckdns.org")`.

### Шаг 6. Swap (1 ГБ RAM — мало для веб-стека)

e2-micro = 1 ГБ RAM. Фронтенд-сборка/Node-бэкенд легко упрутся в память. Добавь 2 ГБ swap:
```bash
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
free -h     # проверить
```

---

## ЧАСТЬ 4. Шпаргалка команд

```bash
# обновить код и перезапустить
cd ~/app && git pull && sudo systemctl restart myapp

# логи приложения / Caddy
journalctl -u myapp -f
journalctl -u caddy -f

# состояние сервисов
sudo systemctl status myapp caddy

# ресурсы
free -h && df -h && top
```

---

## ЧАСТЬ 5. Частые грабли

| Симптом | Причина / решение |
|---|---|
| Telegram не открывает Mini App | URL не HTTPS / невалидный серт / домен не резолвится на IP |
| Caddy не выдаёт сертификат | закрыты порты 80/443, домен не указывает на IP, или порт занят |
| «Копеечные» списания | внешний IPv4 (~$3/мес) или egress >1 ГБ — проверь Billing, ставь бюджет |
| Сервис падает по памяти (OOM) | нет swap на 1 ГБ RAM — добавь swap (Часть 3, шаг 6) |
| Бот: 409 Conflict | где-то запущен второй polling на тот же токен — оставь 1 инстанс |
| Пошёл биллинг за ВМ | не e2-micro, не тот регион, Balanced-диск или включены снапшоты |
| IP сменился после рестарта ВМ | эфемерный IP — обнови A-запись (DuckDNS) или возьми static IP |

---

## TL;DR для следующего Mini App

1. Та же e2-micro (или рядом с ботом — ресурсов хватит на лёгкий проект + swap).
2. При создании ВМ: **Allow HTTP/HTTPS**.
3. DuckDNS-поддомен → внешний IP ВМ.
4. Caddy + Caddyfile → авто-HTTPS.
5. Бэкенд под systemd на `localhost:PORT`, Caddy проксирует.
6. URL `https://...duckdns.org` → BotFather (`/newapp`).
7. Бюджетный алерт включён. Готово.
