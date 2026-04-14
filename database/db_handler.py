from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import aiosqlite

from database.models import TABLES


class Database:
    def __init__(self, db_path: Path):
        self.db_path = db_path

    async def init(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("PRAGMA foreign_keys = ON;")
            for ddl in TABLES:
                await db.execute(ddl)
            await db.commit()

    async def _fetchone(self, query: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(query, params)
            row = await cur.fetchone()
            return dict(row) if row else None

    async def _fetchall(self, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(query, params)
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def _execute(self, query: str, params: tuple[Any, ...] = ()) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(query, params)
            await db.commit()
            return cur.lastrowid

    async def ensure_admin(self, telegram_id: int, username: str | None, full_name: str) -> None:
        user = await self.get_user_by_telegram_id(telegram_id)
        if user:
            return
        await self.add_user(telegram_id, username, full_name, "admin", None, 0.0)

    async def get_user_by_telegram_id(self, telegram_id: int) -> dict[str, Any] | None:
        return await self._fetchone(
            "SELECT * FROM users WHERE telegram_id = ? AND is_active = 1",
            (telegram_id,),
        )

    async def get_user_by_id(self, user_id: int) -> dict[str, Any] | None:
        return await self._fetchone("SELECT * FROM users WHERE id = ?", (user_id,))

    async def add_user(
        self,
        telegram_id: int,
        username: str | None,
        full_name: str,
        role: str,
        object_id: int | None,
        hourly_rate: float,
    ) -> int:
        return await self._execute(
            """
            INSERT INTO users (telegram_id, username, full_name, role, object_id, hourly_rate)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (telegram_id, username, full_name, role, object_id, hourly_rate),
        )

    async def list_users(self, object_id: int | None = None) -> list[dict[str, Any]]:
        if object_id:
            return await self._fetchall(
                "SELECT * FROM users WHERE is_active = 1 AND object_id = ? ORDER BY full_name",
                (object_id,),
            )
        return await self._fetchall("SELECT * FROM users WHERE is_active = 1 ORDER BY full_name")

    async def update_user_role(self, user_id: int, role: str) -> None:
        await self._execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))

    async def assign_user_to_object(self, user_id: int, object_id: int | None) -> None:
        await self._execute("UPDATE users SET object_id = ? WHERE id = ?", (object_id, user_id))

    async def set_hourly_rate(self, user_id: int, rate: float) -> None:
        await self._execute("UPDATE users SET hourly_rate = ? WHERE id = ?", (rate, user_id))

    async def add_object(self, name: str, address: str) -> int:
        return await self._execute(
            "INSERT INTO objects (name, address) VALUES (?, ?)",
            (name, address),
        )

    async def get_objects(self) -> list[dict[str, Any]]:
        return await self._fetchall(
            "SELECT * FROM objects WHERE is_active = 1 ORDER BY name"
        )

    async def archive_object(self, object_id: int) -> None:
        await self._execute("UPDATE objects SET is_active = 0 WHERE id = ?", (object_id,))

    async def clock_in(self, user_id: int, object_id: int) -> int:
        now = datetime.now()
        return await self._execute(
            """
            INSERT INTO time_logs (user_id, object_id, clock_in, date)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, object_id, now.isoformat(timespec="seconds"), now.date().isoformat()),
        )

    async def get_active_time_log(self, user_id: int) -> dict[str, Any] | None:
        return await self._fetchone(
            """
            SELECT * FROM time_logs
            WHERE user_id = ? AND clock_in IS NOT NULL AND clock_out IS NULL
            ORDER BY id DESC LIMIT 1
            """,
            (user_id,),
        )

    async def clock_out(self, time_log_id: int, total_hours: float) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        await self._execute(
            "UPDATE time_logs SET clock_out = ?, total_hours = ? WHERE id = ?",
            (now, total_hours, time_log_id),
        )

    async def get_active_break(self, time_log_id: int) -> dict[str, Any] | None:
        return await self._fetchone(
            "SELECT * FROM breaks WHERE time_log_id = ? AND break_end IS NULL ORDER BY id DESC LIMIT 1",
            (time_log_id,),
        )

    async def start_break(self, time_log_id: int) -> int:
        return await self._execute(
            "INSERT INTO breaks (time_log_id, break_start) VALUES (?, ?)",
            (time_log_id, datetime.now().isoformat(timespec="seconds")),
        )

    async def end_break(self, break_id: int, duration_minutes: int) -> None:
        await self._execute(
            "UPDATE breaks SET break_end = ?, duration_minutes = ? WHERE id = ?",
            (datetime.now().isoformat(timespec="seconds"), duration_minutes, break_id),
        )

    async def get_breaks_for_log(self, time_log_id: int) -> list[dict[str, Any]]:
        return await self._fetchall(
            "SELECT * FROM breaks WHERE time_log_id = ?",
            (time_log_id,),
        )

    async def get_time_logs_for_period(self, user_id: int, from_date: date, to_date: date) -> list[dict[str, Any]]:
        return await self._fetchall(
            """
            SELECT * FROM time_logs
            WHERE user_id = ? AND date BETWEEN ? AND ?
            ORDER BY date DESC
            """,
            (user_id, from_date.isoformat(), to_date.isoformat()),
        )

    async def get_users_on_site(self, object_id: int) -> list[dict[str, Any]]:
        return await self._fetchall(
            """
            SELECT u.full_name, t.clock_in
            FROM time_logs t
            JOIN users u ON u.id = t.user_id
            WHERE t.object_id = ? AND t.clock_out IS NULL
            ORDER BY t.clock_in
            """,
            (object_id,),
        )

    async def get_object_week_report(self, object_id: int, week_start: date, week_end: date) -> list[dict[str, Any]]:
        return await self._fetchall(
            """
            SELECT u.full_name, COALESCE(SUM(t.total_hours), 0) AS hours
            FROM users u
            LEFT JOIN time_logs t ON t.user_id = u.id AND t.date BETWEEN ? AND ?
            WHERE u.object_id = ? AND u.is_active = 1
            GROUP BY u.id
            ORDER BY u.full_name
            """,
            (week_start.isoformat(), week_end.isoformat(), object_id),
        )

    async def save_salary(
        self,
        user_id: int,
        period_start: date,
        period_end: date,
        total_hours: float,
        hourly_rate: float,
        total_amount: float,
    ) -> int:
        return await self._execute(
            """
            INSERT INTO salaries (user_id, period_start, period_end, total_hours, hourly_rate, total_amount)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, period_start.isoformat(), period_end.isoformat(), total_hours, hourly_rate, total_amount),
        )

    async def get_salary_report(self, period_start: date, period_end: date) -> list[dict[str, Any]]:
        return await self._fetchall(
            """
            SELECT u.full_name, s.total_hours, s.hourly_rate, s.total_amount
            FROM salaries s
            JOIN users u ON u.id = s.user_id
            WHERE s.period_start >= ? AND s.period_end <= ?
            ORDER BY u.full_name
            """,
            (period_start.isoformat(), period_end.isoformat()),
        )

    async def get_global_stats(self) -> dict[str, Any]:
        workers = await self._fetchone("SELECT COUNT(*) AS cnt FROM users WHERE role = 'worker' AND is_active = 1")
        objects = await self._fetchone("SELECT COUNT(*) AS cnt FROM objects WHERE is_active = 1")
        payroll = await self._fetchone("SELECT COALESCE(SUM(total_amount), 0) AS total FROM salaries")
        return {
            "workers": workers["cnt"] if workers else 0,
            "objects": objects["cnt"] if objects else 0,
            "payroll": payroll["total"] if payroll else 0.0,
        }

    @staticmethod
    def current_week_range(shift_weeks: int = 0) -> tuple[date, date]:
        today = date.today() + timedelta(days=shift_weeks * 7)
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        return start, end
