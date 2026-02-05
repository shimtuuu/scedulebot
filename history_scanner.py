import asyncio
import datetime as dt
import json
import os
import re
from typing import Optional, Dict, Any, List, Tuple

from telethon import TelegramClient
from telethon.tl.types import Message

# берём пути/настройки из твоего проекта (с абсолютными путями)
from app.settings import CONFIG_PATH, CACHE_DIR, CACHE_INDEX


MONTHS_RU = {
    "января": 1, "февраля": 2, "марта": 3, "апреля": 4,
    "мая": 5, "июня": 6, "июля": 7, "августа": 8,
    "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12
}


def load_config() -> Dict[str, Any]:
    if not os.path.exists(CONFIG_PATH):
        raise FileNotFoundError(f"Нет config.json по пути: {CONFIG_PATH}")
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def cache_init():
    os.makedirs(CACHE_DIR, exist_ok=True)
    if not os.path.exists(CACHE_INDEX):
        with open(CACHE_INDEX, "w", encoding="utf-8") as _:
            pass


def cache_key(group_key: str, date_iso: str) -> str:
    g = group_key.strip().lower().replace("/", "_").replace(" ", "_")
    return f"{g}__{date_iso}"


def cache_path_for(group_key: str, date_iso: str) -> str:
    return os.path.join(CACHE_DIR, cache_key(group_key, date_iso) + ".txt")


def cache_save_change(group_key: str, date_iso: str, cleaned_text: str, meta: Dict[str, Any]):
    # основной файл (последняя версия)
    path = cache_path_for(group_key, date_iso)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(cleaned_text.strip() + "\n")
    os.replace(tmp, path)

    # индекс-лента
    rec = {
        "created_at": dt.datetime.now().isoformat(timespec="seconds"),
        "group_key": group_key,
        "date_iso": date_iso,
        "preview": cleaned_text.strip()[:500],
        **meta,
    }
    with open(CACHE_INDEX, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def extract_date_from_text(text: str) -> Optional[dt.date]:
    t = (text or "").lower()

    # dd.mm или dd.mm.yyyy
    m = re.search(r"\b(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?\b", t)
    if m:
        d = int(m.group(1))
        mo = int(m.group(2))
        y = int(m.group(3)) if m.group(3) else dt.date.today().year
        try:
            return dt.date(y, mo, d)
        except ValueError:
            return None

    # "28 января"
    m = re.search(
        r"\b(\d{1,2})\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\b",
        t
    )
    if m:
        d = int(m.group(1))
        mo = MONTHS_RU.get(m.group(2))
        if not mo:
            return None
        y = dt.date.today().year
        try:
            return dt.date(y, mo, d)
        except ValueError:
            return None

    if "завтра" in t:
        return dt.date.today() + dt.timedelta(days=1)
    if "сегодня" in t:
        return dt.date.today()

    return None


def clean_change_text(raw: str) -> str:
    s = raw or ""
    s = re.sub(r"\*+", "", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def detect_group_key(text: str) -> Optional[str]:
    """
    Ловим группы вида:
    о-Э 924/1
    Э 924/1
    Э924/1
    Э 924 1
    """
    t = (text or "").replace("ё", "е")
    t = re.sub(r"\s+", " ", t).strip().lower()

    # со слэшем
    m = re.search(r"(?:\bо\s*-\s*)?([a-zа-я]+)\s*([0-9]{3,4})\s*/\s*([0-9]{1,3})\b", t, flags=re.I)
    if m:
        letters = m.group(1).strip().lower()
        num = m.group(2).strip()
        sub = m.group(3).strip()
        return f"{letters} {num}/{sub}"

    # без слэша
    m = re.search(r"(?:\bо\s*-\s*)?([a-zа-я]+)\s*([0-9]{3,4})\s+([0-9]{1,3})\b", t, flags=re.I)
    if m:
        letters = m.group(1).strip().lower()
        num = m.group(2).strip()
        sub = m.group(3).strip()
        return f"{letters} {num}/{sub}"

    return None

def strip_date_and_group(cleaned: str, group_key: str) -> str:
    s = cleaned

    # убрать даты
    s = re.sub(r"(?i)\b(\d{1,2})\.(\d{1,2})(\.\d{4})?\b", "", s)
    s = re.sub(
        r"(?i)\b(\d{1,2})\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\b",
        "",
        s
    )

    # убрать слова
    s = re.sub(r"(?i)\bсегодня\b|\bзавтра\b", "", s)

    # убрать группу во всех вариантах
    variants = [
        group_key,
        group_key.upper(),
        "о-" + group_key,
        ("о-" + group_key).upper(),
        group_key.replace(" ", ""),
        group_key.replace(" ", "-"),
        ("о-" + group_key).replace(" ", ""),
        ("о-" + group_key).replace(" ", "-"),
        "о-",
        "о –",
        "о —",
    ]
    for v in variants:
        s = s.replace(v, "")

    # чистка мусора в начале
    s = s.strip()
    s = re.sub(r"^[,\-\s]+", "", s)
    s = re.sub(r"\n{3,}", "\n\n", s)

    return s.strip()

def wanted_dates(mode: str) -> List[str]:
    mode = (mode or "").strip().lower()
    today = dt.date.today()

    if mode in ("today", "сегодня"):
        return [today.isoformat()]
    if mode in ("tomorrow", "завтра"):
        return [(today + dt.timedelta(days=1)).isoformat()]
    if mode in ("7", "7days", "week", "неделя"):
        return [(today + dt.timedelta(days=i)).isoformat() for i in range(7)]

    # default: today+tomorrow
    return [today.isoformat(), (today + dt.timedelta(days=1)).isoformat()]


async def scan_history_and_fill_cache(
    api_id: int,
    api_hash: str,
    chat_id: int,
    mode: str,
    limit: int = 4000,
    topic_ids: Optional[List[int]] = None,
) -> Tuple[int, int, List[str]]:
    """
    Возвращает: scanned, saved, debug_notes
    """
    cache_init()
    need = set(wanted_dates(mode))
    notes: List[str] = []

    client = TelegramClient("history_scanner_session", api_id, api_hash)
    await client.start()

    entity = await client.get_entity(chat_id)

    scanned = 0
    saved = 0

    # читаем последние limit сообщений (по всем темам)
    async for m in client.iter_messages(entity, limit=limit):
        scanned += 1

        if not isinstance(m, Message):
            continue
        if not (m.message and isinstance(m.message, str)):
            continue

        # фильтр тем (если задан)
        if topic_ids:
            top_id = getattr(m, "reply_to_top_id", None)
            if top_id not in topic_ids:
                continue

        raw = m.message

        d = extract_date_from_text(raw)
        if not d:
            continue
        date_iso = d.isoformat()
        if date_iso not in need:
            continue

        g = detect_group_key(raw)
        if not g:
            continue

        cleaned = clean_change_text(raw)
        body = strip_date_and_group(cleaned, g)
        final_text = body if body else cleaned

        cache_save_change(
            group_key=g,
            date_iso=date_iso,
            cleaned_text=final_text,
            meta={
                "source": "history_backfill",
                "chat_id": chat_id,
                "thread_id": getattr(m, "reply_to_top_id", None),
                "message_id": m.id,
                "msg_date": (m.date.isoformat() if m.date else None),
            }
        )
        saved += 1

    await client.disconnect()

    notes.append(f"need_dates={sorted(list(need))}")
    notes.append(f"topic_filter={'none' if not topic_ids else topic_ids}")
    return scanned, saved, notes


async def main_async():
    cfg = load_config()

    api_id = int(cfg["tg_api_id"])
    api_hash = cfg["tg_api_hash"]

    chat_id = int(cfg.get("history_chat_id", -1002363991498))
    mode = str(cfg.get("history_mode", "2days"))
    limit = int(cfg.get("history_limit_per_topic", 4000))

    topic_ids = cfg.get("history_topic_ids")
    if topic_ids is not None:
        # нормализуем тип
        try:
            topic_ids = [int(x) for x in topic_ids]
        except Exception:
            topic_ids = None

    scanned, saved, notes = await scan_history_and_fill_cache(
        api_id=api_id,
        api_hash=api_hash,
        chat_id=chat_id,
        mode=mode,
        limit=limit,
        topic_ids=topic_ids,
    )

    print(f"[OK] scanned={scanned} saved={saved}")
    print(f"[OK] cache_dir={CACHE_DIR}")
    print(f"[OK] index={CACHE_INDEX}")
    for n in notes:
        print("[INFO]", n)


def main():
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
