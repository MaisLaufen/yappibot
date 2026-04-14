from datetime import date, datetime, timedelta

from aiogram import F, Router
from aiogram.types import Message

from database import Database
from utils.calculations import (
    calculate_break_minutes,
    calculate_overtime_compensation,
    calculate_salary,
    calculate_total_hours,
)
from utils.validators import can_clock_in, can_clock_out, can_end_break, can_start_break

router = Router()


def _period_dates(kind: str) -> tuple[date, date]:
    today = date.today()
    if kind == "month":
        start = today.replace(day=1)
    elif kind == "week":
        start = today - timedelta(days=today.weekday())
    else:
        start = today
    return start, today


@router.message(F.text == "Приход")
async def clock_in(message: Message, db: Database, db_user: dict) -> None:
    ok, error = can_clock_in(await db.get_active_time_log(db_user["id"]))
    if not ok:
        await message.answer(error)
        return
    if not db_user.get("object_id"):
        await message.answer("❌ Вы не привязаны к объекту.")
        return
    await db.clock_in(db_user["id"], db_user["object_id"])
    await message.answer(f"✅ Приход отмечен в {datetime.now().strftime('%H:%M')}")


@router.message(F.text == "Уход")
async def clock_out(message: Message, db: Database, db_user: dict) -> None:
    active_log = await db.get_active_time_log(db_user["id"])
    ok, error = can_clock_out(active_log)
    if not ok:
        await message.answer(error)
        return

    breaks = await db.get_breaks_for_log(active_log["id"])
    minutes = calculate_break_minutes(breaks)
    total_hours = calculate_total_hours(active_log["clock_in"], datetime.now(), minutes)
    await db.clock_out(active_log["id"], total_hours)
    await message.answer(f"✅ Уход отмечен. За день отработано: {total_hours:.2f} ч")


@router.message(F.text == "Начать перерыв")
async def start_break(message: Message, db: Database, db_user: dict) -> None:
    active_log = await db.get_active_time_log(db_user["id"])
    active_break = await db.get_active_break(active_log["id"]) if active_log else None
    ok, error = can_start_break(active_log, active_break)
    if not ok:
        await message.answer(error)
        return
    await db.start_break(active_log["id"])
    await message.answer("☕ Перерыв начат.")


@router.message(F.text == "Завершить перерыв")
async def end_break(message: Message, db: Database, db_user: dict) -> None:
    active_log = await db.get_active_time_log(db_user["id"])
    if not active_log:
        await message.answer("❌ Активная смена не найдена.")
        return
    active_break = await db.get_active_break(active_log["id"])
    ok, error = can_end_break(active_break)
    if not ok:
        await message.answer(error)
        return
    start = datetime.fromisoformat(active_break["break_start"])
    duration = int((datetime.now() - start).total_seconds() // 60)
    await db.end_break(active_break["id"], duration)
    await message.answer(f"✅ Перерыв завершен ({duration} мин).")


@router.message(F.text == "История")
async def history(message: Message, db: Database, db_user: dict) -> None:
    rows = await db.get_time_logs_for_period(db_user["id"], date.today() - timedelta(days=30), date.today())
    if not rows:
        await message.answer("История пуста.")
        return
    lines = ["🗂 Последние отметки:"]
    for row in rows[:10]:
        lines.append(
            f"- {row['date']}: {row.get('clock_in', '-')[:16]} -> {str(row.get('clock_out', '-'))[:16]}, "
            f"{row.get('total_hours') or 0:.2f} ч"
        )
    await message.answer("\n".join(lines))


@router.message(F.text == "Моя статистика")
async def stats(message: Message, db: Database, db_user: dict) -> None:
    start, end = _period_dates("week")
    logs = await db.get_time_logs_for_period(db_user["id"], start, end)
    breaks_map: dict[int, list[dict]] = {}
    for log in logs:
        breaks_map[log["id"]] = await db.get_breaks_for_log(log["id"])

    compensation = calculate_overtime_compensation(logs, breaks_map)
    total_hours = compensation["regular_hours"] + compensation["overtime_hours"]
    worked_days = int(compensation["worked_days"])
    avg_day = total_hours / worked_days if worked_days else 0.0
    hourly_rate = float(db_user.get("hourly_rate") or 0)
    salary = calculate_salary(compensation["weighted_hours"], hourly_rate)
    await message.answer(
        "📌 Статистика за неделю\n"
        f"Ставка: {hourly_rate:.2f} / час\n"
        f"Обычные часы: {compensation['regular_hours']:.2f}\n"
        f"Переработка (x2): {compensation['overtime_hours']:.2f}\n"
        f"Итого фактических часов: {total_hours:.2f}\n"
        f"Итого оплачиваемых часов: {compensation['weighted_hours']:.2f}\n"
        f"Рабочие дни: {worked_days}\n"
        f"Среднее в день: {avg_day:.2f}\n"
        f"Начислено: {salary:.2f}"
    )
