"""Експорт записів і статистики: CSV (завжди) та Google Sheets (опціонально)."""
import csv
import io
import os

from app.config import CURRENCY

BOOKINGS_HEADER = ["ID", "Дата", "Час", "Майстер", "Послуга", f"Ціна ({CURRENCY})",
                   "Ім'я", "Телефон"]


def _booking_to_row(b) -> list:
    dt = b["start_at"]
    day, time = (dt.split(" ", 1) + [""])[:2]
    return [
        b["id"], day, time, b["master_name"], b["service_name"],
        b["price"] or 0, b["user_name"], b["phone"],
    ]


def build_bookings_csv(rows) -> bytes:
    """CSV усіх актуальних записів. utf-8-sig — щоб Excel коректно відкрив кирилицю."""
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(BOOKINGS_HEADER)
    for b in rows:
        writer.writerow(_booking_to_row(b))
    return buf.getvalue().encode("utf-8-sig")


def build_stats_csv(sections: list[tuple[str, list[list]]]) -> bytes:
    """sections: список (заголовок, рядки). Кожен рядок — список клітинок."""
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    for title, table in sections:
        writer.writerow([title])
        for row in table:
            writer.writerow(row)
        writer.writerow([])
    return buf.getvalue().encode("utf-8-sig")


def google_sheets_configured() -> bool:
    return bool(os.getenv("GOOGLE_CREDENTIALS_FILE") and os.getenv("GOOGLE_SHEET_ID"))


def push_bookings_to_sheets(rows) -> tuple[bool, str]:
    """Вивантажує записи в Google Sheets. Повертає (успіх, повідомлення).

    Потрібно:
      pip install gspread google-auth
      .env: GOOGLE_CREDENTIALS_FILE=path/to/service_account.json
            GOOGLE_SHEET_ID=<id таблиці>
    Сервісному акаунту треба надати доступ до таблиці (поділитися за його email).
    """
    if not google_sheets_configured():
        return (
            False,
            "Google Sheets не налаштовано.\n"
            "Додайте у .env GOOGLE_CREDENTIALS_FILE та GOOGLE_SHEET_ID "
            "(деталі в README) або скористайтеся експортом у CSV.",
        )
    try:
        import gspread  # type: ignore
        from google.oauth2.service_account import Credentials  # type: ignore
    except ImportError:
        return (
            False,
            "Не встановлені бібліотеки. Виконайте:\n"
            "pip install gspread google-auth\n"
            "або скористайтеся експортом у CSV.",
        )

    try:
        scopes = ["https://www.googleapis.com/auth/spreadsheets"]
        creds = Credentials.from_service_account_file(
            os.getenv("GOOGLE_CREDENTIALS_FILE"), scopes=scopes
        )
        client = gspread.authorize(creds)
        sheet = client.open_by_key(os.getenv("GOOGLE_SHEET_ID")).sheet1
        sheet.clear()
        data = [BOOKINGS_HEADER] + [_booking_to_row(b) for b in rows]
        sheet.update(data, value_input_option="USER_ENTERED")
        return True, f"✅ Вивантажено {len(rows)} записів у Google Sheets."
    except Exception as e:  # noqa: BLE001
        return False, f"Помилка вивантаження в Google Sheets: {e}"
