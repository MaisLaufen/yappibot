def can_clock_in(active_log: dict | None) -> tuple[bool, str]:
    if active_log:
        return False, "❌ У вас уже есть активная смена."
    return True, ""


def can_clock_out(active_log: dict | None) -> tuple[bool, str]:
    if not active_log:
        return False, "❌ Нельзя отметить уход без активной смены."
    return True, ""


def can_start_break(active_log: dict | None, active_break: dict | None) -> tuple[bool, str]:
    if not active_log:
        return False, "❌ Сначала отметьте приход."
    if active_break:
        return False, "❌ Нельзя начать второй перерыв, не завершив первый."
    return True, ""


def can_end_break(active_break: dict | None) -> tuple[bool, str]:
    if not active_break:
        return False, "❌ Нет активного перерыва."
    return True, ""
