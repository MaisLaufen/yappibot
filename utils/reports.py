from __future__ import annotations

import csv
import io
from datetime import date

from aiogram.types import BufferedInputFile


def build_week_report_text(object_name: str, rows: list[dict], period_start: date, period_end: date) -> str:
    lines = [f"📊 Отчет по объекту: {object_name}", f"Период: {period_start} - {period_end}", ""]
    total = 0.0
    for row in rows:
        hours = float(row.get("hours", 0) or 0)
        total += hours
        lines.append(f"- {row.get('full_name', 'Без имени')}: {hours:.2f} ч")
    lines.append("")
    lines.append(f"Итого человеко-часов: {total:.2f}")
    return "\n".join(lines)


def build_week_report_csv(rows: list[dict], filename: str = "week_report.csv") -> BufferedInputFile:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ФИО", "Часы"])
    for row in rows:
        writer.writerow([row.get("full_name", ""), row.get("hours", 0)])
    return BufferedInputFile(output.getvalue().encode("utf-8"), filename=filename)


def build_global_report_text(stats: dict) -> str:
    return (
        "📈 Глобальная статистика\n"
        f"Объектов: {stats.get('objects', 0)}\n"
        f"Рабочих: {stats.get('workers', 0)}\n"
        f"Фонд зарплаты: {stats.get('payroll', 0):.2f}"
    )
