from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def worker_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Приход"), KeyboardButton(text="Уход")],
            [KeyboardButton(text="Начать перерыв"), KeyboardButton(text="Завершить перерыв")],
            [KeyboardButton(text="Моя статистика"), KeyboardButton(text="История")],
        ],
        resize_keyboard=True,
    )


def foreman_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Приход"), KeyboardButton(text="Уход")],
            [KeyboardButton(text="Начать перерыв"), KeyboardButton(text="Завершить перерыв")],
            [KeyboardButton(text="Моя статистика"), KeyboardButton(text="Мои рабочие")],
            [KeyboardButton(text="Кто на объекте"), KeyboardButton(text="Отчет за неделю")],
        ],
        resize_keyboard=True,
    )


def admin_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Объекты"), KeyboardButton(text="Пользователи")],
            [KeyboardButton(text="Глобальная статистика"), KeyboardButton(text="Отчеты")],
            [KeyboardButton(text="Управление ставками")],
        ],
        resize_keyboard=True,
    )


def admin_objects_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Добавить объект"), KeyboardButton(text="Список объектов")],
            [KeyboardButton(text="Архивировать объект")],
            [KeyboardButton(text="Назад в админ-меню")],
        ],
        resize_keyboard=True,
    )


def admin_users_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Добавить пользователя"), KeyboardButton(text="Список пользователей")],
            [KeyboardButton(text="Изменить роль"), KeyboardButton(text="Привязать к объекту")],
            [KeyboardButton(text="Установить ставку"), KeyboardButton(text="Рассчитать зарплату")],
            [KeyboardButton(text="Назад в админ-меню")],
        ],
        resize_keyboard=True,
    )
