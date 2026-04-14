from datetime import datetime

from aiogram import F, Router
from aiogram.types import Message

from database import Database
from utils.reports import build_week_report_csv, build_week_report_text

router = Router()


def _ensure_foreman(role: str) -> bool:
    return role in {"foreman", "admin"}


@router.message(F.text == "Мои рабочие")
async def my_workers(
    message: Message,
    db: Database,
    db_user: dict | None = None,
    role: str | None = None,
) -> None:
    if not _ensure_foreman(role):
        return
    if not db_user:
        await message.answer("❌ Вы не зарегистрированы. Обратитесь к администратору.")
        return
    object_id = db_user.get("object_id")
    if not object_id:
        await message.answer("Объект не назначен.")
        return
    users = await db.list_users(object_id=object_id)
    workers = [u for u in users if u["role"] == "worker"]
    if not workers:
        await message.answer("На объекте пока нет рабочих.")
        return
    await message.answer("👷 Рабочие:\n" + "\n".join(f"- {u['full_name']}" for u in workers))


@router.message(F.text == "Кто на объекте")
async def who_on_site(
    message: Message,
    db: Database,
    db_user: dict | None = None,
    role: str | None = None,
) -> None:
    if not _ensure_foreman(role):
        return
    if not db_user:
        await message.answer("❌ Вы не зарегистрированы. Обратитесь к администратору.")
        return
    object_id = db_user.get("object_id")
    if not object_id:
        await message.answer("Объект не назначен.")
        return
    rows = await db.get_users_on_site(object_id)
    if not rows:
        await message.answer("Сейчас на объекте никого нет.")
        return
    lines = ["🏗 Сейчас на объекте:"]
    for row in rows:
        start = datetime.fromisoformat(row["clock_in"])
        delta = datetime.now() - start
        hours = round(delta.total_seconds() / 3600, 2)
        lines.append(f"- {row['full_name']} (с {start:%H:%M}, {hours:.2f} ч)")
    await message.answer("\n".join(lines))


@router.message(F.text == "Отчет за неделю")
async def week_report(
    message: Message,
    db: Database,
    db_user: dict | None = None,
    role: str | None = None,
) -> None:
    if not _ensure_foreman(role):
        return
    if not db_user:
        await message.answer("❌ Вы не зарегистрированы. Обратитесь к администратору.")
        return
    object_id = db_user.get("object_id")
    if not object_id:
        await message.answer("Объект не назначен.")
        return
    start, end = db.current_week_range(0)
    rows = await db.get_object_week_report(object_id, start, end)
    text = build_week_report_text(f"#{object_id}", rows, start, end)
    await message.answer(text)
    await message.answer_document(build_week_report_csv(rows))
