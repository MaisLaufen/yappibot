from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

from database import Database


class AuthMiddleware(BaseMiddleware):
    def __init__(self, db: Database):
        self.db = db

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        data["db"] = self.db
        data.setdefault("role", None)
        data.setdefault("db_user", None)

        message: Message | None = event if isinstance(event, Message) else data.get("event_message")
        if not message or not message.from_user:
            return await handler(event, data)

        command = (message.text or "").split()[0]
        if command in {"/start", "/help"}:
            return await handler(event, data)

        user = await self.db.get_user_by_telegram_id(message.from_user.id)
        if not user:
            await message.answer("❌ Вы не зарегистрированы. Обратитесь к администратору.")
            return

        data["db_user"] = user
        data["role"] = user["role"]
        return await handler(event, data)
