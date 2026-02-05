import os
import re
from telegram import Update
from telegram.ext import ContextTypes

from .groups import refresh_groups, guess_group_from_filename
from .parsing import extract_date_from_text, clean_change_text
from .db import db_get_topic_binding, db_save_change
from .cache import cache_save_change


def _strip_date_and_group(cleaned: str, group_key: str) -> str:
    # максимально простой вариант — удаляем упоминание группы
    s = cleaned
    for v in [
        group_key, group_key.upper(),
        "о-" + group_key, ("о-" + group_key).upper(),
        group_key.replace(" ", ""), group_key.replace(" ", "").upper(),
        group_key.replace(" ", "-"), group_key.replace(" ", "-").upper(),
    ]:
        s = s.replace(v, "")
    return s.strip()


def _detect_group_fuzzy(text: str) -> Optional[str]:
    """
    Ловим группу из текста по шаблону, без алиасов.
    Поддерживает: о-Э 924/1, Э 924/1, э924/1, э 924 1
    """
    import re
    t = (text or "").lower()
    m = re.search(r"(?:\bо\s*-\s*)?([a-zа-я]+)\s*([0-9]{3,4})\s*/\s*([0-9]{1,3})\b", t, flags=re.I)
    if not m:
        m = re.search(r"(?:\bо\s*-\s*)?([a-zа-я]+)\s*([0-9]{3,4})\s+([0-9]{1,3})\b", t, flags=re.I)
        if not m:
            return None
    return f"{m.group(1).strip().lower()} {m.group(2).strip()}/{m.group(3).strip()}"


async def handle_changes(update: Update, context: ContextTypes.DEFAULT_TYPE, schedules_dir: str, log):
    msg = update.effective_message
    chat = update.effective_chat
    if not msg or not chat or not msg.text:
        return

    # лог, чтобы видеть, что вообще прилетает
    log.info(
        "MSG seen: chat=%s type=%s thread=%s text_head=%r",
        chat.id, chat.type, getattr(msg, "message_thread_id", None), msg.text[:70]
    )

    refresh_groups(schedules_dir)

    raw = msg.text
    date_obj = extract_date_from_text(raw)
    if not date_obj:
        return

    # 1) пытаемся вытащить группу из текста
    group_key = _detect_group_fuzzy(raw)

    # 2) если не нашли — пробуем биндинг темы
    if not group_key:
        thread_id = getattr(msg, "message_thread_id", None)
        if thread_id is not None:
            group_key = db_get_topic_binding(chat.id, thread_id)

    if not group_key:
        return

    cleaned = clean_change_text(raw)
    body = _strip_date_and_group(cleaned, group_key)
    final_text = body if body else cleaned
    date_iso = date_obj.isoformat()

    # 1) кэш (главное)
    cache_save_change(
        group_key=group_key,
        date_iso=date_iso,
        cleaned_text=final_text,
        meta={
            "message_id": msg.message_id,
            "chat_id": chat.id,
            "thread_id": getattr(msg, "message_thread_id", None),
        }
    )

    # 2) БД (вторично)
    try:
        db_save_change(
            group_key=group_key,
            date_iso=date_iso,
            raw_text=raw,
            cleaned_text=final_text,
            message_id=msg.message_id,
            chat_id=chat.id,
            thread_id=getattr(msg, "message_thread_id", None),
        )
    except Exception as e:
        log.error("DB save failed (ignored): %s", e)

    log.info("CHANGE saved: group=%s date=%s msg_id=%s", group_key, date_iso, msg.message_id)


async def handle_schedule_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает файлы расписаний (Excel/PDF) из каналов/групп."""
    msg = update.effective_message
    chat = update.effective_chat
    if not msg or not chat or not msg.document:
        return
    
    # Проверяем расширение файла
    file_name = msg.document.file_name or ""
    if not file_name.lower().endswith(('.xlsx', '.pdf')):
        return
    
    log = context.application.logging if hasattr(context.application, 'logging') else None
    
    # Определяем группу из названия файла
    group_key = guess_group_from_filename(file_name)
    if not group_key:
        # Пробуем определить из текста сообщения
        if msg.caption:
            group_key = _detect_group_fuzzy(msg.caption)
    
    if not group_key:
        if log:
            log.info("Could not detect group from file: %s", file_name)
        return
    
    if log:
        log.info("Schedule file received: %s for group %s", file_name, group_key)
    
    # Скачиваем файл
    schedules_dir = context.bot_data.get("SCHEDULES_DIR", "schedules")
    os.makedirs(schedules_dir, exist_ok=True)
    
    # Формируем имя файла
    safe_name = re.sub(r'[^\w\s\-_\.]', '', file_name).strip()
    if not safe_name:
        safe_name = f"{group_key.replace(' ', '_')}.xlsx"
    
    file_path = os.path.join(schedules_dir, safe_name)
    
    try:
        file = await msg.document.get_file()
        await file.download_to_drive(file_path)
        if log:
            log.info("Schedule file saved: %s", file_path)
        
        # Обновляем группы
        refresh_groups(schedules_dir)
        
        # Отвечаем в чат
        await msg.reply_text(f"✅ Расписание сохранено: {group_key.upper()}")
        
    except Exception as e:
        if log:
            log.error("Failed to save schedule file: %s", e)
        await msg.reply_text(f"⚠️ Ошибка сохранения файла: {e}")
