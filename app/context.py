"""Контекст поточного користувача (tenant) для демо-режиму.

У DEMO_MODE кожен користувач працює з власною ізольованою БД-«пісочницею».
Мідлвара `TenantMiddleware` кладе сюди `user_id` на час обробки апдейта, а
`db.get_db()` і `core.notifications.notify_admins()` читають його звідси.

Поза демо-режимом значення не використовується (одна глобальна БД).
"""
from contextvars import ContextVar

current_user_id: ContextVar[int | None] = ContextVar("current_user_id", default=None)
