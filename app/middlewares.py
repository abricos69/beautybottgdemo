"""Мідлвари aiogram."""
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from app.context import current_user_id


class TenantMiddleware(BaseMiddleware):
    """Кладе id поточного користувача в ContextVar на час обробки апдейта.

    У DEMO_MODE саме це визначає, з якою БД-пісочницею працює `db.get_db()` та
    кому надсилає `notify_admins()`. Поза демо — нешкідлива (значення не
    використовується). Реєструється як outer-мідлвара рівня update, після
    вбудованої `UserContextMiddleware`, тож `event_from_user` уже доступний.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        token = current_user_id.set(user.id) if user is not None else None
        try:
            return await handler(event, data)
        finally:
            if token is not None:
                current_user_id.reset(token)
