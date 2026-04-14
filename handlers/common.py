from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from database import Database
from keyboards.reply import admin_menu, foreman_menu, worker_menu

router = Router()


def menu_by_role(role: str):
    if role == "admin":
        return admin_menu()
    if role == "foreman":
        return foreman_menu()
    return worker_menu()


@router.message(Command("start"))
async def start_cmd(message: Message, db: Database) -> None:
    if not message.from_user:
        return
    user = await db.get_user_by_telegram_id(message.from_user.id)
    if not user:
        await message.answer("Вы не зарегистрированы. Обратитесь к администратору.")
        return
    await message.answer(
        "🏗 Главное меню",
        reply_markup=menu_by_role(user["role"]),
    )


@router.message(Command("help"))
async def help_cmd(message: Message) -> None:
    await message.answer(
        "/start - Главное меню\n"
        "/help - Справка\n"
        "/stats - Быстрая статистика\n"
        "/status - Текущий статус\n"
        "/cancel - Отмена текущего действия"
    )


@router.message(Command("cancel"))
async def cancel_cmd(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Действие отменено.")


@router.message(Command("status"))
async def status_cmd(message: Message, db_user: dict) -> None:
    await message.answer(f"Ваш статус роли: {db_user['role']}")


@router.message(Command("stats"))
async def quick_stats(message: Message) -> None:
    await message.answer("Используйте кнопку 'Моя статистика' в главном меню.")
