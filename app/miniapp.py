import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo, KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import ContextTypes

log = logging.getLogger(__name__)


def _miniapp_keyboard(webapp_url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🚀 Выбрать группу (Mini App)", web_app=WebAppInfo(url=webapp_url))]
    ])


MAIN_KB = ReplyKeyboardMarkup(
    [
        [KeyboardButton("📅 Сегодня"), KeyboardButton("📆 Завтра")],
        [KeyboardButton("📚 Неделя"), KeyboardButton("🏷 Сменить группу")],
        [KeyboardButton("📋 Список групп")],
    ],
    resize_keyboard=True,
)


async def miniapp_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправляет сообщение с кнопкой для открытия Mini App"""
    msg = update.effective_message
    if not msg:
        return

    webapp_url = (context.bot_data.get("WEBAPP_URL") or "").strip()
    if not webapp_url:
        await msg.reply_text("⚠️ webapp_url не задан в config.json")
        return

    await msg.reply_text(
        "🏷 Выбор группы через Mini App:\n\n"
        "Нажми кнопку ниже 👇",
        reply_markup=_miniapp_keyboard(webapp_url)
    )
