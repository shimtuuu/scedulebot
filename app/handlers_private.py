import datetime as dt
import os
import re

from telegram import Update, KeyboardButton, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.error import TimedOut, NetworkError
from telegram.ext import ContextTypes

from .groups import refresh_groups, resolve_group, GROUPS
from .excel import excel_to_day_message
from .cache import cache_get_change
from .db import db_get_change
from .settings import (
    BTN_TODAY, BTN_TOMORROW, BTN_WEEK, BTN_CHANGE_GROUP, BTN_LIST_GROUPS
)

from .week_png import (
    get_png_path, should_regen_png, render_week_png_from_excel,
    optimize_png_for_telegram, format_last_updated
)


MAIN_KB = ReplyKeyboardMarkup(
    [
        [KeyboardButton(BTN_TODAY), KeyboardButton(BTN_TOMORROW)],
        [KeyboardButton(BTN_WEEK), KeyboardButton(BTN_CHANGE_GROUP)],
        [KeyboardButton(BTN_LIST_GROUPS)],
    ],
    resize_keyboard=True,
)

# ---------- helpers: human header ----------
MONTHS_GEN = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля",
    5: "мая", 6: "июня", 7: "июля", 8: "августа",
    9: "сентября", 10: "октября", 11: "ноября", 12: "декабря"
}


def human_day_line(day: dt.date) -> str:
    today = dt.date.today()
    if day == today:
        return f"Сегодня, {day.day} {MONTHS_GEN[day.month]}"
    if day == today + dt.timedelta(days=1):
        return f"Завтра, {day.day} {MONTHS_GEN[day.month]}"
    return f"{day.day} {MONTHS_GEN[day.month]} {day.year}"


def pretty_group(group_key: str, keep_o_prefix: bool = True) -> str:
    if not group_key:
        return ""

    g = group_key.strip().lower().replace("ё", "е")
    g = re.sub(r"\s+", " ", g)

    LETTER_MAP = {"э": "Э", "п": "П", "л": "Л", "т": "Т", "ю": "Ю", "к": "К"}

    m = re.match(r"([а-яa-z])\s*([0-9]{3,4})\s*/\s*([0-9]+)", g)
    if not m:
        core = g.upper()
        return f"о-{core}" if keep_o_prefix and not core.startswith("О-") else core

    letter_raw, number, sub = m.group(1), m.group(2), m.group(3)
    letter = LETTER_MAP.get(letter_raw, letter_raw.upper())
    core = f"{letter} {number}/{sub}"
    return f"о-{core}" if keep_o_prefix else core


# ---------- helpers: cleanup & formatting ----------
_DATE_LINE_RE = re.compile(
    r"(?i)\b(\d{1,2})\.(\d{1,2})(\.\d{4})?\b|"
    r"\b(\d{1,2})\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\b|"
    r"\bсегодня\b|\bзавтра\b"
)
_GROUP_LINE_RE = re.compile(r"(?i)^\s*о?\s*-\s*[a-zа-яё]+\s*\d{3,4}\s*/\s*\d+\s*$")


def normalize_arrows(s: str) -> str:
    s = s.replace("→", "➡️").replace("➡", "➡️")
    return s


from typing import List

def remove_garbage_lines(lines: List[str]) -> List[str]:
    out = []
    for ln in lines:
        x = (ln or "").strip()
        if not x:
            continue
        if re.fullmatch(r"[➡️→,\-–—•\s]+", x):
            continue
        if _DATE_LINE_RE.fullmatch(x.lower()):
            continue
        if _GROUP_LINE_RE.match(x):
            continue

        y = _DATE_LINE_RE.sub("", x).strip()
        y = re.sub(r"^[➡️→,\s]+", "", y).strip()
        y = re.sub(r"\s{2,}", " ", y).strip()
        if not y:
            continue

        out.append(y)
    return out


def is_lesson_start(line: str) -> bool:
    s = (line or "").strip().lower()
    if re.match(r"^\d+\s*занятие\b", s):
        return True
    if re.match(r"^\d{1,2}:\d{2}\s*[–—-]\s*\d{1,2}:\d{2}", s):
        return True
    return False


def split_rooms_to_lines(text: str) -> str:
    """
    Сохраняем ▫️ как разделитель "занятие ▫️ предмет",
    и делаем одну "➡️" только для кабинетов.
    Если в строке две стрелки — первая становится ▫️.
    """
    if not text:
        return text

    s = normalize_arrows(text)
    s = re.sub(r"\s*➡️\s*", " ➡️ ", s).strip()

    parts = s.split(" ➡️ ")
    if len(parts) >= 3:
        left = parts[0].strip()
        mid = parts[1].strip()
        right = " ➡️ ".join(parts[2:]).strip()
        right = right.replace("➡️", "").strip()
        s = f"{left} ▫️ {mid} ➡️ {right}"
    else:
        s = " ➡️ ".join(p.strip() for p in parts if p.strip())

    if "➡️" not in s:
        return s

    left, right = s.split("➡️", 1)
    left = left.rstrip()
    right = right.strip()

    rooms = [p.strip() for p in right.split(",") if p.strip()]
    if len(rooms) <= 1:
        return f"{left}➡️ {right}".strip()

    out = []
    for i, r in enumerate(rooms):
        if i != len(rooms) - 1 and not r.endswith(","):
            r += ","
        out.append(r)

    return f"{left}➡️ \n" + "\n".join(out)


def format_change_body(raw_text: str) -> str:
    txt = (raw_text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    txt = normalize_arrows(txt)

    lines = [ln.strip() for ln in txt.split("\n")]
    lines = remove_garbage_lines(lines)
    lines = [split_rooms_to_lines(ln) for ln in lines]

    out = []  # type: list
    for ln in lines:
        if is_lesson_start(ln) and out:
            if out[-1] != "":
                out.append("")
        out.append(ln)

    final = []  # type: list
    for ln in out:
        if ln == "" and (not final or final[-1] == ""):
            continue
        final.append(ln)

    while final and final[0] == "":
        final.pop(0)
    while final and final[-1] == "":
        final.pop()

    return "\n".join(final).strip()


# ---------- user group state ----------
def groups_hint(schedules_dir: str) -> str:
    refresh_groups(schedules_dir)
    if not GROUPS:
        return (
            f"⚠️ Я не нашёл ни одного .xlsx в папке <b>{schedules_dir}</b>.\n"
            "Закинь туда файлы расписания и нажми /start заново."
        )
    keys = sorted(GROUPS.keys())
    preview = ", ".join(keys[:18]) + (" ..." if len(keys) > 18 else "")
    return (
        "🏷 Выбери группу (напиши текстом).\n"
        "Пример: <b>Э 924/1</b>\n\n"
        f"Нашёл группы: {preview}"
    )


def get_user_group(context: ContextTypes.DEFAULT_TYPE):
    g = context.user_data.get("group_key")
    return g if isinstance(g, str) and g else None


def set_user_group(context: ContextTypes.DEFAULT_TYPE, g: str):
    context.user_data["group_key"] = g


def clear_user_group(context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("group_key", None)


def get_change_any(group_key: str, date_iso: str):
    t = db_get_change(group_key, date_iso)
    if t:
        return t
    return cache_get_change(group_key, date_iso)


# ---------- handlers ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    schedules_dir = context.bot_data["SCHEDULES_DIR"]
    refresh_groups(schedules_dir)

    await update.effective_message.reply_text(
        "йо ✌️ выбери группу и жми кнопки снизу.",
        reply_markup=MAIN_KB
    )

    if not get_user_group(context):
        await update.effective_message.reply_html(groups_hint(schedules_dir), reply_markup=MAIN_KB)


async def change_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    schedules_dir = context.bot_data["SCHEDULES_DIR"]
    clear_user_group(context)
    await update.effective_message.reply_html(groups_hint(schedules_dir), reply_markup=MAIN_KB)


async def list_groups(update: Update, context: ContextTypes.DEFAULT_TYPE):
    schedules_dir = context.bot_data["SCHEDULES_DIR"]
    refresh_groups(schedules_dir)

    if not GROUPS:
        await update.effective_message.reply_html(groups_hint(schedules_dir), reply_markup=MAIN_KB)
        return

    keys = sorted(GROUPS.keys())
    text = "📋 <b>Доступные группы</b>\n\n" + "\n".join(
        f"• <b>{pretty_group(k, keep_o_prefix=False)}</b>" for k in keys[:120]
    )
    if len(keys) > 120:
        text += f"\n\n…и ещё {len(keys) - 120} (слишком много 😅)"
    await update.effective_message.reply_html(text, reply_markup=MAIN_KB)


async def send_day(update: Update, context: ContextTypes.DEFAULT_TYPE, day: dt.date):
    schedules_dir = context.bot_data["SCHEDULES_DIR"]
    refresh_groups(schedules_dir)

    g = get_user_group(context)
    if not g:
        await update.effective_message.reply_html(groups_hint(schedules_dir), reply_markup=MAIN_KB)
        return

    cfg = GROUPS.get(g)
    if not cfg:
        clear_user_group(context)
        await update.effective_message.reply_html(
            "⚠️ Группа пропала (файл удалили/переименовали). Выбери заново:\n\n" + groups_hint(schedules_dir),
            reply_markup=MAIN_KB
        )
        return

    date_iso = day.isoformat()
    change = get_change_any(g, date_iso)

    if change:
        body = format_change_body(change)
        head = human_day_line(day)
        group_line = pretty_group(g, keep_o_prefix=True)
        msg = f"⚡ <b>Есть изменения</b>\n{head}\n\n{group_line}\n\n{body}"
        await update.effective_message.reply_html(msg, reply_markup=MAIN_KB)
        return

    excel_path = cfg["excel_path"]
    msg = excel_to_day_message(excel_path, day)
    await update.effective_message.reply_html(msg, reply_markup=MAIN_KB)


async def send_week(update: Update, context: ContextTypes.DEFAULT_TYPE):
    schedules_dir = context.bot_data["SCHEDULES_DIR"]
    refresh_groups(schedules_dir)

    g = get_user_group(context)
    if not g:
        await update.effective_message.reply_html(groups_hint(schedules_dir), reply_markup=MAIN_KB)
        return

    cfg = GROUPS.get(g)
    if not cfg:
        clear_user_group(context)
        await update.effective_message.reply_html(
            "⚠️ Группа пропала (файл удалили/переименовали). Выбери заново:\n\n" + groups_hint(schedules_dir),
            reply_markup=MAIN_KB
        )
        return

    excel_path = cfg["excel_path"]
    if not os.path.exists(excel_path):
        await update.effective_message.reply_text("⚠️ Файл расписания не найден.", reply_markup=MAIN_KB)
        return

    # Отправляем оригинальный файл
    caption = f"📚 <b>Расписание на всю неделю</b>\n<b>{pretty_group(g, keep_o_prefix=False)}</b>"
    
    last_err = None
    for attempt in range(1, 4):
        try:
            with open(excel_path, "rb") as f:
                await update.effective_message.reply_document(
                    f,
                    caption=caption,
                    parse_mode=ParseMode.HTML,
                    reply_markup=MAIN_KB,
                    filename=os.path.basename(excel_path)
                )
            last_err = None
            break
        except (TimedOut, NetworkError) as e:
            last_err = e
            import asyncio
            await asyncio.sleep(2 * attempt)
        except Exception as e:
            last_err = e
            break

    if last_err:
        await update.effective_message.reply_text(f"⚠️ Не смог отправить файл: {last_err}", reply_markup=MAIN_KB)


# ========== INLINE KEYBOARD ==========
def get_inline_menu() -> InlineKeyboardMarkup:
    """Возвращает inline-кнопки для быстрого доступа."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📅 Сегодня", callback_data="today"),
            InlineKeyboardButton("📆 Завтра", callback_data="tomorrow"),
        ],
        [
            InlineKeyboardButton("📚 Вся неделя", callback_data="week"),
            InlineKeyboardButton("🏷 Сменить группу", callback_data="change_group"),
        ],
        [
            InlineKeyboardButton("🚀 Выбрать в Mini App", callback_data="miniapp"),
        ]
    ])


async def show_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает меню с inline-кнопками."""
    g = get_user_group(context)
    if g:
        text = f"📍 Ваша группа: <b>{pretty_group(g, keep_o_prefix=False)}</b>\n\nВыберите действие:"
    else:
        text = "⚠️ Группа не выбрана\n\nВыберите действие:"
    
    await update.effective_message.reply_html(
        text,
        reply_markup=get_inline_menu()
    )


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает нажатия inline-кнопок."""
    query = update.callback_query
    if not query or not query.message:
        return
    
    await query.answer()
    data = query.data
    
    # Получаем chat_id для отправки сообщений
    chat_id = query.message.chat_id
    
    if data == "today":
        await _send_schedule_for_day(context, chat_id, dt.date.today())
    elif data == "tomorrow":
        await _send_schedule_for_day(context, chat_id, dt.date.today() + dt.timedelta(days=1))
    elif data == "week":
        await _send_schedule_week(context, chat_id)
    elif data == "change_group":
        schedules_dir = context.bot_data["SCHEDULES_DIR"]
        clear_user_group(context)
        await context.bot.send_message(
            chat_id=chat_id,
            text=groups_hint(schedules_dir),
            reply_markup=MAIN_KB,
            parse_mode='HTML'
        )
    elif data == "miniapp":
        webapp_url = (context.bot_data.get("WEBAPP_URL") or "").strip()
        if webapp_url:
            from telegram import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
            kb = InlineKeyboardMarkup([
                [InlineKeyboardButton("🚀 Открыть Mini App", web_app=WebAppInfo(url=webapp_url))]
            ])
            await context.bot.send_message(
                chat_id=chat_id,
                text="🏷 Выбор группы через Mini App:\n\nНажми кнопку ниже 👇",
                reply_markup=kb
            )


async def _send_schedule_for_day(context, chat_id, day):
    """Отправляет расписание на день."""
    schedules_dir = context.bot_data["SCHEDULES_DIR"]
    refresh_groups(schedules_dir)
    
    g = get_user_group(context)
    if not g:
        await context.bot.send_message(
            chat_id=chat_id,
            text=groups_hint(schedules_dir),
            reply_markup=MAIN_KB,
            parse_mode='HTML'
        )
        return
    
    cfg = GROUPS.get(g)
    if not cfg:
        clear_user_group(context)
        await context.bot.send_message(
            chat_id=chat_id,
            text="⚠️ Группа пропала. Выбери заново:\n\n" + groups_hint(schedules_dir),
            reply_markup=MAIN_KB,
            parse_mode='HTML'
        )
        return
    
    date_iso = day.isoformat()
    change = get_change_any(g, date_iso)
    
    if change:
        body = format_change_body(change)
        head = human_day_line(day)
        group_line = pretty_group(g, keep_o_prefix=True)
        msg = f"⚡ <b>Есть изменения</b>\n{head}\n\n{group_line}\n\n{body}"
        await context.bot.send_message(chat_id=chat_id, text=msg, reply_markup=MAIN_KB, parse_mode='HTML')
        return
    
    excel_path = cfg["excel_path"]
    msg = excel_to_day_message(excel_path, day)
    await context.bot.send_message(chat_id=chat_id, text=msg, reply_markup=MAIN_KB, parse_mode='HTML')


async def _send_schedule_week(context, chat_id):
    """Отправляет расписание на неделю."""
    schedules_dir = context.bot_data["SCHEDULES_DIR"]
    refresh_groups(schedules_dir)
    
    g = get_user_group(context)
    if not g:
        await context.bot.send_message(
            chat_id=chat_id,
            text=groups_hint(schedules_dir),
            reply_markup=MAIN_KB,
            parse_mode='HTML'
        )
        return
    
    cfg = GROUPS.get(g)
    if not cfg:
        clear_user_group(context)
        await context.bot.send_message(
            chat_id=chat_id,
            text="⚠️ Группа пропала. Выбери заново:\n\n" + groups_hint(schedules_dir),
            reply_markup=MAIN_KB,
            parse_mode='HTML'
        )
        return
    
    excel_path = cfg["excel_path"]
    if not os.path.exists(excel_path):
        await context.bot.send_message(
            chat_id=chat_id,
            text="⚠️ Файл расписания не найден.",
            reply_markup=MAIN_KB
        )
        return
    
    caption = f"📚 <b>Расписание на всю неделю</b>\n<b>{pretty_group(g, keep_o_prefix=False)}</b>"
    
    try:
        with open(excel_path, "rb") as f:
            await context.bot.send_document(
                chat_id=chat_id,
                document=f,
                caption=caption,
                reply_markup=MAIN_KB,
                parse_mode='HTML',
                filename=os.path.basename(excel_path)
            )
    except Exception as e:
        await context.bot.send_message(
            chat_id=chat_id,
            text=f"⚠️ Ошибка отправки файла: {e}",
            reply_markup=MAIN_KB
        )


import json
import logging

log = logging.getLogger(__name__)


async def _handle_webapp_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает данные от Mini App"""
    msg = update.effective_message
    if not msg or not update.message or not update.message.web_app_data:
        return

    raw = update.message.web_app_data.data or ""
    log.info("WebApp data received: %s", raw)
    
    try:
        data = json.loads(raw)
    except Exception as e:
        log.error("Failed to parse WebApp data: %s", e)
        await msg.reply_text("⚠️ Mini App прислал кривые данные 😅")
        return

    if data.get("type") != "set_group":
        log.warning("Unknown WebApp data type: %s", data.get("type"))
        return

    group_key = (data.get("group_key") or "").strip().lower()
    
    log.info("Group selected via WebApp: key=%s", group_key)
    
    if not group_key:
        await msg.reply_text("⚠️ Пустая группа.")
        return

    context.user_data["group_key"] = group_key
    
    # Send confirmation message with inline menu
    await msg.reply_text(
        f"✅ <b>Группа выбрана!</b>\n\n"
        f"📚 Группа: <code>{pretty_group(group_key, keep_o_prefix=False)}</code>\n\n"
        f"Выбери действие:",
        parse_mode="HTML",
        reply_markup=get_inline_menu()
    )
    log.info("Group confirmation sent to user")


async def handle_webapp_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик данных от Mini App (высокий приоритет)"""
    if not update.message or not update.message.web_app_data:
        return
    
    await _handle_webapp_data(update, context)


async def handle_private_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return
    
    if not update.message.text:
        return

    text = update.message.text.strip()

    if text == BTN_TODAY:
        await send_day(update, context, dt.date.today())
        return
    if text == BTN_TOMORROW:
        await send_day(update, context, dt.date.today() + dt.timedelta(days=1))
        return
    if text == BTN_WEEK:
        await send_week(update, context)
        return
    if text == BTN_CHANGE_GROUP:
        await change_group(update, context)
        return
    if text == BTN_LIST_GROUPS:
        await list_groups(update, context)
        return

    schedules_dir = context.bot_data["SCHEDULES_DIR"]
    refresh_groups(schedules_dir)

    resolved = resolve_group(text)
    if resolved and resolved in GROUPS:
        set_user_group(context, resolved)
        # Показываем inline-кнопки после выбора группы
        await update.message.reply_text(
            f"✅ Группа сохранена: {pretty_group(resolved, keep_o_prefix=False)}\n\nВыберите расписание:",
            reply_markup=get_inline_menu()
        )
        return

    if get_user_group(context):
        await show_menu(update, context)
    else:
        await update.message.reply_html(groups_hint(schedules_dir), reply_markup=MAIN_KB)
