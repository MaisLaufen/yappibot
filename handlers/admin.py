from datetime import date, timedelta
import sqlite3

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from database import Database
from keyboards.reply import admin_menu, admin_objects_menu, admin_users_menu
from utils.calculations import calculate_overtime_compensation, calculate_salary
from utils.reports import build_global_report_text

router = Router()


class AdminStates(StatesGroup):
    object_name = State()
    object_address = State()
    object_archive_id = State()

    user_tg_id = State()
    user_username = State()
    user_full_name = State()
    user_role = State()
    user_object_id = State()
    user_rate = State()

    role_user_id = State()
    role_value = State()

    assign_user_id = State()
    assign_object_id = State()

    rate_user_id = State()
    rate_value = State()

    salary_user_id = State()
    salary_days = State()


def _is_admin(role: str | None) -> bool:
    return role == "admin"


async def _resolve_user(db: Database, raw_id: int) -> dict | None:
    user = await db.get_user_by_id(raw_id)
    if user:
        return user
    return await db.get_user_by_telegram_id(raw_id)


@router.message(F.text == "Объекты")
async def objects_help(message: Message, role: str | None = None) -> None:
    if not _is_admin(role):
        return
    await message.answer("Раздел объектов:", reply_markup=admin_objects_menu())


@router.message(F.text == "Пользователи")
async def users_help(message: Message, role: str | None = None) -> None:
    if not _is_admin(role):
        return
    await message.answer("Раздел пользователей:", reply_markup=admin_users_menu())


@router.message(F.text == "Управление ставками")
async def rates_help(message: Message, role: str | None = None) -> None:
    if not _is_admin(role):
        return
    await message.answer("Откройте раздел 'Пользователи' и выберите 'Установить ставку'.")


@router.message(F.text == "Глобальная статистика")
async def global_stats(message: Message, db: Database, role: str | None = None) -> None:
    if not _is_admin(role):
        return
    stats = await db.get_global_stats()
    await message.answer(build_global_report_text(stats))


@router.message(F.text == "Отчеты")
async def salary_report_help(message: Message, role: str | None = None) -> None:
    if not _is_admin(role):
        return
    await message.answer("Откройте раздел 'Пользователи' и выберите 'Рассчитать зарплату'.")


@router.message(F.text == "Назад в админ-меню")
async def back_to_admin_menu(message: Message, role: str | None = None, state: FSMContext | None = None) -> None:
    if not _is_admin(role):
        return
    if state:
        await state.clear()
    await message.answer("🏗 Главное меню администратора", reply_markup=admin_menu())


@router.message(F.text == "Список объектов")
async def object_list(message: Message, db: Database, role: str | None = None) -> None:
    if not _is_admin(role):
        return
    objects = await db.get_objects()
    if not objects:
        await message.answer("Объекты не найдены.")
        return
    await message.answer("\n".join(f"{o['id']}: {o['name']} ({o['address']})" for o in objects))


@router.message(F.text == "Добавить объект")
async def object_add_start(message: Message, role: str | None = None, state: FSMContext | None = None) -> None:
    if not _is_admin(role):
        return
    if state is None:
        return
    await state.set_state(AdminStates.object_name)
    await message.answer("Введите название объекта:")


@router.message(AdminStates.object_name)
async def object_add_name(message: Message, state: FSMContext) -> None:
    await state.update_data(object_name=(message.text or "").strip())
    await state.set_state(AdminStates.object_address)
    await message.answer("Введите адрес объекта:")


@router.message(AdminStates.object_address)
async def object_add_address(message: Message, db: Database, state: FSMContext) -> None:
    data = await state.get_data()
    name = data.get("object_name", "")
    address = (message.text or "").strip()
    if not name:
        await state.clear()
        await message.answer("Ошибка ввода. Начните заново.")
        return
    object_id = await db.add_object(name, address)
    await state.clear()
    await message.answer(f"✅ Объект создан, ID={object_id}", reply_markup=admin_objects_menu())


@router.message(F.text == "Архивировать объект")
async def object_archive_start(message: Message, role: str | None = None, state: FSMContext | None = None) -> None:
    if not _is_admin(role) or state is None:
        return
    await state.set_state(AdminStates.object_archive_id)
    await message.answer("Введите ID объекта для архивирования:")


@router.message(AdminStates.object_archive_id)
async def object_archive_finish(message: Message, db: Database, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer("Введите числовой ID объекта.")
        return
    await db.archive_object(int(text))
    await state.clear()
    await message.answer("✅ Объект архивирован.", reply_markup=admin_objects_menu())


@router.message(F.text == "Список пользователей")
async def users_list(message: Message, db: Database, role: str | None = None) -> None:
    if not _is_admin(role):
        return
    users = await db.list_users()
    await message.answer("\n".join(f"{u['id']}: {u['full_name']} ({u['role']})" for u in users) or "Пусто")


@router.message(F.text == "Добавить пользователя")
async def user_add_start(message: Message, role: str | None = None, state: FSMContext | None = None) -> None:
    if not _is_admin(role) or state is None:
        return
    await state.set_state(AdminStates.user_tg_id)
    await message.answer("Введите Telegram ID пользователя (число):")


@router.message(AdminStates.user_tg_id)
async def user_add_tg_id(message: Message, state: FSMContext, db: Database) -> None:
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer("Telegram ID должен быть числом.")
        return
    telegram_id = int(text)
    existing = await db.get_user_by_telegram_id(telegram_id)
    if existing:
        await state.clear()
        await message.answer(
            "❌ Пользователь с таким Telegram ID уже существует:\n"
            f"{existing['full_name']} ({existing['role']})",
            reply_markup=admin_users_menu(),
        )
        return
    await state.update_data(telegram_id=telegram_id)
    await state.set_state(AdminStates.user_username)
    await message.answer("Введите username (или '-' если нет):")


@router.message(AdminStates.user_username)
async def user_add_username(message: Message, state: FSMContext) -> None:
    username = (message.text or "").strip()
    await state.update_data(username=None if username == "-" else username)
    await state.set_state(AdminStates.user_full_name)
    await message.answer("Введите ФИО:")


@router.message(AdminStates.user_full_name)
async def user_add_full_name(message: Message, state: FSMContext) -> None:
    await state.update_data(full_name=(message.text or "").strip())
    await state.set_state(AdminStates.user_role)
    await message.answer("Введите роль: worker / foreman / admin")


@router.message(AdminStates.user_role)
async def user_add_role(message: Message, state: FSMContext) -> None:
    role = (message.text or "").strip().lower()
    if role not in {"worker", "foreman", "admin"}:
        await message.answer("Недопустимая роль. Введите: worker / foreman / admin")
        return
    await state.update_data(user_role=role)
    await state.set_state(AdminStates.user_object_id)
    await message.answer("Введите ID объекта (или 0, если без объекта):")


@router.message(AdminStates.user_object_id)
async def user_add_object_id(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer("ID объекта должен быть числом.")
        return
    await state.update_data(object_id=int(text))
    await state.set_state(AdminStates.user_rate)
    await message.answer("Введите почасовую ставку (например 550.5):")


@router.message(AdminStates.user_rate)
async def user_add_finish(message: Message, db: Database, state: FSMContext) -> None:
    try:
        rate = float((message.text or "").strip().replace(",", "."))
    except ValueError:
        await message.answer("Ставка должна быть числом.")
        return
    data = await state.get_data()
    try:
        await db.add_user(
            telegram_id=data["telegram_id"],
            username=data["username"],
            full_name=data["full_name"],
            role=data["user_role"],
            object_id=None if data["object_id"] == 0 else data["object_id"],
            hourly_rate=rate,
        )
    except sqlite3.IntegrityError:
        await state.clear()
        await message.answer(
            "❌ Пользователь с таким Telegram ID уже зарегистрирован.",
            reply_markup=admin_users_menu(),
        )
        return
    await state.clear()
    await message.answer("✅ Пользователь добавлен.", reply_markup=admin_users_menu())


@router.message(F.text == "Изменить роль")
async def role_start(message: Message, role: str | None = None, state: FSMContext | None = None) -> None:
    if not _is_admin(role) or state is None:
        return
    await state.set_state(AdminStates.role_user_id)
    await message.answer("Введите user_id или telegram_id пользователя:")


@router.message(AdminStates.role_user_id)
async def role_user_id(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer("ID должен быть числом.")
        return
    await state.update_data(raw_user_id=int(text))
    await state.set_state(AdminStates.role_value)
    await message.answer("Введите новую роль: worker / foreman / admin")


@router.message(AdminStates.role_value)
async def role_finish(message: Message, db: Database, state: FSMContext) -> None:
    new_role = (message.text or "").strip().lower()
    if new_role not in {"worker", "foreman", "admin"}:
        await message.answer("Недопустимая роль.")
        return
    data = await state.get_data()
    user = await _resolve_user(db, data["raw_user_id"])
    if not user:
        await state.clear()
        await message.answer("Пользователь не найден.", reply_markup=admin_users_menu())
        return
    await db.update_user_role(user["id"], new_role)
    await state.clear()
    await message.answer("✅ Роль обновлена.", reply_markup=admin_users_menu())


@router.message(F.text == "Привязать к объекту")
async def assign_start(message: Message, role: str | None = None, state: FSMContext | None = None) -> None:
    if not _is_admin(role) or state is None:
        return
    await state.set_state(AdminStates.assign_user_id)
    await message.answer("Введите user_id или telegram_id пользователя:")


@router.message(AdminStates.assign_user_id)
async def assign_user_id(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer("ID пользователя должен быть числом.")
        return
    await state.update_data(raw_user_id=int(text))
    await state.set_state(AdminStates.assign_object_id)
    await message.answer("Введите ID объекта:")


@router.message(AdminStates.assign_object_id)
async def assign_finish(message: Message, db: Database, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer("ID объекта должен быть числом.")
        return
    data = await state.get_data()
    user = await _resolve_user(db, data["raw_user_id"])
    if not user:
        await state.clear()
        await message.answer("Пользователь не найден.", reply_markup=admin_users_menu())
        return
    await db.assign_user_to_object(user["id"], int(text))
    await state.clear()
    await message.answer(
        f"✅ Привязка обновлена: {user['full_name']} -> объект {int(text)}.",
        reply_markup=admin_users_menu(),
    )


@router.message(F.text == "Установить ставку")
async def rate_start(message: Message, role: str | None = None, state: FSMContext | None = None) -> None:
    if not _is_admin(role) or state is None:
        return
    await state.set_state(AdminStates.rate_user_id)
    await message.answer("Введите user_id или telegram_id пользователя:")


@router.message(AdminStates.rate_user_id)
async def rate_user_id(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer("ID пользователя должен быть числом.")
        return
    await state.update_data(raw_user_id=int(text))
    await state.set_state(AdminStates.rate_value)
    await message.answer("Введите новую ставку:")


@router.message(AdminStates.rate_value)
async def rate_finish(message: Message, db: Database, state: FSMContext) -> None:
    try:
        rate = float((message.text or "").strip().replace(",", "."))
    except ValueError:
        await message.answer("Ставка должна быть числом.")
        return
    data = await state.get_data()
    user = await _resolve_user(db, data["raw_user_id"])
    if not user:
        await state.clear()
        await message.answer("Пользователь не найден.", reply_markup=admin_users_menu())
        return
    await db.set_hourly_rate(user["id"], rate)
    await state.clear()
    await message.answer("✅ Ставка обновлена.", reply_markup=admin_users_menu())


@router.message(F.text == "Рассчитать зарплату")
async def salary_start(message: Message, role: str | None = None, state: FSMContext | None = None) -> None:
    if not _is_admin(role) or state is None:
        return
    await state.set_state(AdminStates.salary_user_id)
    await message.answer("Введите user_id или telegram_id пользователя:")


@router.message(AdminStates.salary_user_id)
async def salary_user_id(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer("ID пользователя должен быть числом.")
        return
    await state.update_data(raw_user_id=int(text))
    await state.set_state(AdminStates.salary_days)
    await message.answer("Введите количество дней для расчета (например 7):")


@router.message(AdminStates.salary_days)
async def salary_finish(message: Message, db: Database, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer("Введите число дней.")
        return
    days = int(text)
    data = await state.get_data()
    user = await _resolve_user(db, data["raw_user_id"])
    if not user:
        await state.clear()
        await message.answer("Пользователь не найден.", reply_markup=admin_users_menu())
        return
    user_id = user["id"]
    end = date.today()
    start = end - timedelta(days=days)
    logs = await db.get_time_logs_for_period(user_id, start, end)
    breaks_map: dict[int, list[dict]] = {}
    for log in logs:
        breaks_map[log["id"]] = await db.get_breaks_for_log(log["id"])
    compensation = calculate_overtime_compensation(logs, breaks_map)
    total_hours = compensation["weighted_hours"]
    amount = calculate_salary(total_hours, float(user.get("hourly_rate") or 0))
    await db.save_salary(user_id, start, end, total_hours, float(user.get("hourly_rate") or 0), amount)
    await state.clear()
    await message.answer(
        "✅ Расчет выполнен.\n"
        f"Обычные часы: {compensation['regular_hours']:.2f}\n"
        f"Переработка (x2): {compensation['overtime_hours']:.2f}\n"
        f"Оплачиваемые часы: {total_hours:.2f}\n"
        f"Начислено: {amount:.2f}",
        reply_markup=admin_users_menu(),
    )
