from __future__ import annotations

from datetime import date, datetime, time, timedelta


def _to_dt(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(value)


def calculate_break_minutes(breaks: list[dict]) -> int:
    minutes = 0
    for item in breaks:
        if item.get("break_start") and item.get("break_end"):
            start = _to_dt(item["break_start"])
            end = _to_dt(item["break_end"])
            minutes += int((end - start).total_seconds() // 60)
    return minutes


def calculate_total_hours(clock_in: str | datetime, clock_out: str | datetime, break_minutes: int) -> float:
    start = _to_dt(clock_in)
    end = _to_dt(clock_out)
    work_seconds = max(0, (end - start).total_seconds() - (break_minutes * 60))
    return round(work_seconds / 3600, 2)


def calculate_salary(total_hours: float, hourly_rate: float) -> float:
    return round(total_hours * hourly_rate, 2)


def _split_interval_by_day(start: datetime, end: datetime) -> dict[date, float]:
    day_hours: dict[date, float] = {}
    cursor = start
    while cursor < end:
        next_day = datetime.combine((cursor + timedelta(days=1)).date(), time.min)
        segment_end = min(end, next_day)
        hours = (segment_end - cursor).total_seconds() / 3600
        day = cursor.date()
        day_hours[day] = day_hours.get(day, 0.0) + hours
        cursor = segment_end
    return day_hours


def calculate_daily_hour_buckets(logs: list[dict], breaks_map: dict[int, list[dict]]) -> dict[date, float]:
    day_hours: dict[date, float] = {}
    for log in logs:
        if not log.get("clock_in") or not log.get("clock_out"):
            continue

        start = _to_dt(log["clock_in"])
        end = _to_dt(log["clock_out"])
        if end <= start:
            continue

        worked_segments: list[tuple[datetime, datetime]] = [(start, end)]
        for br in breaks_map.get(log["id"], []):
            if not br.get("break_start") or not br.get("break_end"):
                continue
            b_start = _to_dt(br["break_start"])
            b_end = _to_dt(br["break_end"])
            if b_end <= b_start:
                continue

            updated: list[tuple[datetime, datetime]] = []
            for seg_start, seg_end in worked_segments:
                if b_end <= seg_start or b_start >= seg_end:
                    updated.append((seg_start, seg_end))
                    continue
                if b_start > seg_start:
                    updated.append((seg_start, b_start))
                if b_end < seg_end:
                    updated.append((b_end, seg_end))
            worked_segments = updated

        for seg_start, seg_end in worked_segments:
            for d, hrs in _split_interval_by_day(seg_start, seg_end).items():
                day_hours[d] = day_hours.get(d, 0.0) + hrs

    return day_hours


def calculate_overtime_compensation(
    logs: list[dict],
    breaks_map: dict[int, list[dict]],
    regular_limit_hours: float = 9.0,
    overtime_coef: float = 2.0,
) -> dict[str, float]:
    day_hours = calculate_daily_hour_buckets(logs, breaks_map)
    regular_hours = 0.0
    overtime_hours = 0.0

    for hrs in day_hours.values():
        regular_hours += min(hrs, regular_limit_hours)
        overtime_hours += max(0.0, hrs - regular_limit_hours)

    weighted_hours = regular_hours + overtime_hours * overtime_coef
    return {
        "regular_hours": round(regular_hours, 2),
        "overtime_hours": round(overtime_hours, 2),
        "weighted_hours": round(weighted_hours, 2),
        "worked_days": len(day_hours),
    }
