import os
import sys
import json
import subprocess
from telegram import Update
from telegram.ext import ContextTypes

from .cache import cache_last_changes
from .db import db_set_topic_binding
from .groups import refresh_groups
from .config_loader import is_admin
from .settings import CONFIG_PATH, HISTORY_SCANNER_PATH, CACHE_DIR, CACHE_INDEX


# =========================
# /checkforall
# =========================
async def check_for_all(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    user = update.effective_user

    if not is_admin(getattr(user, "id", None), context.bot_data["ADMINS"]):
        await msg.reply_text("⛔ /checkforall только для админов.")
        return

    rows = cache_last_changes(limit=3)
    if not rows:
        await msg.reply_text(
            "❌ В кэше нет ни одного пойманного изменения.\n"
            "Это значит: бот ещё не получил или не подтянул изменения."
        )
        return

    out = "🧾 <b>Последние изменения</b>\n"
    for i, r in enumerate(rows, 1):
        out += (
            f"\n<b>{i})</b> 📅 {r.get('date_iso')} | <b>{r.get('group_key')}</b>\n"
            f"<i>{r.get('created_at')}</i>\n"
            f"{r.get('preview')}\n"
        )

    await msg.reply_html(out)


# =========================
# /bindtopic
# =========================
async def bind_topic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    chat = update.effective_chat
    user = update.effective_user

    if not is_admin(getattr(user, "id", None), context.bot_data["ADMINS"]):
        await msg.reply_text("⛔ /bindtopic только для админов.")
        return

    thread_id = getattr(msg, "message_thread_id", None)
    if thread_id is None:
        await msg.reply_text("⚠️ Команду нужно писать внутри темы.")
        return

    if not context.args:
        await msg.reply_text("Формат: /bindtopic <группа>")
        return

    group_key = " ".join(context.args).lower()
    refresh_groups(context.bot_data["SCHEDULES_DIR"])

    db_set_topic_binding(chat.id, thread_id, group_key, getattr(user, "id", None))
    await msg.reply_text(f"✅ Тема привязана к группе: {group_key}")


# =========================
# /backfill
# =========================
async def backfill(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    user = update.effective_user

    if not is_admin(getattr(user, "id", None), context.bot_data["ADMINS"]):
        await msg.reply_text("⛔ /backfill только для админов.")
        return

    if not os.path.exists(HISTORY_SCANNER_PATH):
        await msg.reply_text(f"⚠️ history_scanner.py не найден: {HISTORY_SCANNER_PATH}")
        return

    mode = context.args[0] if context.args else "2days"

    # обновим history_mode в config.json (сканер читает оттуда)
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        cfg["history_mode"] = mode
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception as e:
        await msg.reply_text(f"❌ Ошибка записи config.json: {e}")
        return

    await msg.reply_text(f"🧲 Подтягиваю историю… режим: {mode}")

    proc = subprocess.run(
        [sys.executable, HISTORY_SCANNER_PATH],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if proc.returncode == 0:
        tail = "\n".join((proc.stdout or "").splitlines()[-10:]) or "(нет вывода)"
        await msg.reply_text("✅ История подтянута.\n\n" + tail)
    else:
        tail_err = "\n".join((proc.stderr or "").splitlines()[-14:]) or "(нет stderr)"
        await msg.reply_text("❌ Ошибка при backfill\n\n" + tail_err)


# =========================
# /diagcache
# =========================
async def diag_cache(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    user = update.effective_user

    if not is_admin(getattr(user, "id", None), context.bot_data["ADMINS"]):
        await msg.reply_text("⛔ /diagcache только для админов.")
        return

    index_ok = os.path.exists(CACHE_INDEX)

    txt_files = []
    if os.path.exists(CACHE_DIR):
        txt_files = [f for f in os.listdir(CACHE_DIR) if f.lower().endswith(".txt")]

    session_ok = os.path.exists("history_scanner_session.session")

    index_lines = 0
    if index_ok:
        try:
            with open(CACHE_INDEX, "r", encoding="utf-8") as f:
                index_lines = sum(1 for _ in f)
        except Exception:
            index_lines = -1

    await msg.reply_text(
        "🧪 diagcache\n"
        f"CACHE_DIR: {CACHE_DIR}\n"
        f"INDEX: {CACHE_INDEX}\n"
        f"index.jsonl: {'OK' if index_ok else 'NO'} (lines={index_lines})\n"
        f"txt files: {len(txt_files)}\n"
        f"telethon session: {'OK' if session_ok else 'NO'}"
    )
