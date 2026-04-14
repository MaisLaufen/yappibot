import asyncio
import logging

from aiogram import Bot, Dispatcher, Router
from aiogram.types import ErrorEvent

from config import get_settings
from database import Database
from handlers.admin import router as admin_router
from handlers.common import router as common_router
from handlers.foreman import router as foreman_router
from handlers.worker import router as worker_router
from middlewares.auth import AuthMiddleware


async def on_error(event: ErrorEvent) -> None:
    logging.exception("Unhandled error: %s", event.exception)
    if event.update.message:
        await event.update.message.answer("⚠️ Произошла ошибка. Попробуйте позже.")


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[logging.FileHandler("bot.log", encoding="utf-8"), logging.StreamHandler()],
    )

    settings = get_settings()
    db = Database(settings.db_path)
    await db.init()

    bot = Bot(settings.bot_token)
    dp = Dispatcher()
    dp.error.register(on_error)

    # Global middleware adds db and validates auth for non-public commands.
    dp.message.middleware(AuthMiddleware(db))

    root_router = Router()
    root_router.include_router(common_router)
    root_router.include_router(worker_router)
    root_router.include_router(foreman_router)
    root_router.include_router(admin_router)
    dp.include_router(root_router)

    for admin_id in settings.admin_ids:
        await db.ensure_admin(admin_id, None, f"Admin {admin_id}")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
