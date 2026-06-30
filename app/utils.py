"""Допоміжні функції загального призначення."""
from html import escape


def esc(value) -> str:
    """Екранує текст для безпечної вставки в HTML-повідомлення Telegram."""
    return escape(str(value), quote=False)
