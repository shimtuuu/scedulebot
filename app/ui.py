from telegram import KeyboardButton, ReplyKeyboardMarkup
from .settings import (
    BTN_TODAY, BTN_TOMORROW, BTN_WEEK, BTN_CHANGE_GROUP, BTN_LIST_GROUPS
)

MAIN_KB = ReplyKeyboardMarkup(
    [
        [KeyboardButton(BTN_TODAY), KeyboardButton(BTN_TOMORROW)],
        [KeyboardButton(BTN_WEEK), KeyboardButton(BTN_CHANGE_GROUP)],
        [KeyboardButton(BTN_LIST_GROUPS)],
    ],
    resize_keyboard=True
)
