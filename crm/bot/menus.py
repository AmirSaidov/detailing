from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

BOOK_BUTTON = "📅 Записаться"
STATUS_BUTTON = "ℹ️ Статус заказа"
ADMIN_BUTTON = "📞 Связаться с админом"

FREE_ORDERS_BUTTON = "🆕 Свободные заказы"
ORDERS_BUTTON = "📋 Заказы"
REFRESH_BUTTON = "🔄 Обновить заказы"

ALL_BUTTONS = {
    BOOK_BUTTON, STATUS_BUTTON, ADMIN_BUTTON,
    FREE_ORDERS_BUTTON, ORDERS_BUTTON, REFRESH_BUTTON, "📋 Мои заказы",
}


def master_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=FREE_ORDERS_BUTTON), KeyboardButton(text=ORDERS_BUTTON)],
            [KeyboardButton(text=REFRESH_BUTTON)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def client_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BOOK_BUTTON), KeyboardButton(text=STATUS_BUTTON)],
            [KeyboardButton(text=ADMIN_BUTTON)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )
