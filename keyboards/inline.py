from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def confirm_keyboard(action: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Да", callback_data=f"{action}:yes"),
                InlineKeyboardButton(text="Нет", callback_data=f"{action}:no"),
            ]
        ]
    )


def period_keyboard(prefix: str = "period") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="День", callback_data=f"{prefix}:day"),
                InlineKeyboardButton(text="Неделя", callback_data=f"{prefix}:week"),
                InlineKeyboardButton(text="Месяц", callback_data=f"{prefix}:month"),
            ]
        ]
    )


def week_select_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Текущая", callback_data="week:current"),
                InlineKeyboardButton(text="Прошлая", callback_data="week:previous"),
            ]
        ]
    )
