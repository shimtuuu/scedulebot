import re
import datetime as dt
from typing import Optional

from .settings import MONTHS_RU
from .groups import norm_for_match, resolve_group


# =========================
# DATE PARSING
# =========================
def extract_date_from_text(text: str) -> Optional[dt.date]:
    t = (text or "").lower()

    # 28.01 или 28.01.2026
    m = re.search(r"\b(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?\b", t)
    if m:
        d = int(m.group(1))
        mo = int(m.group(2))
        y = int(m.group(3)) if m.group(3) else dt.date.today().year
        try:
            return dt.date(y, mo, d)
        except ValueError:
            return None

    # 28 января
    m = re.search(
        r"\b(\d{1,2})\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\b",
        t,
    )
    if m:
        try:
            return dt.date(dt.date.today().year, MONTHS_RU[m.group(2)], int(m.group(1)))
        except ValueError:
            return None

    if "завтра" in t:
        return dt.date.today() + dt.timedelta(days=1)
    if "сегодня" in t:
        return dt.date.today()

    return None


# =========================
# GROUP PARSING
# =========================
def extract_group_from_text(text: str) -> Optional[str]:
    """
    Пытаемся найти группу в тексте через aliases из groups.py
    """
    t_norm = norm_for_match(text)
    return resolve_group(t_norm)


# =========================
# CLEANING
# =========================
def clean_change_text(raw: str) -> str:
    s = raw or ""
    s = s.replace("▫️", "→").replace("➡️", "→")
    s = re.sub(r"\*+", "", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def strip_date_and_group(cleaned: str, group_key: str) -> str:
    s = cleaned

    # убрать даты
    s = re.sub(r"(?i)\b\d{1,2}\.\d{1,2}(\.\d{4})?\b", "", s)
    s = re.sub(
        r"(?i)\b\d{1,2}\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\b",
        "",
        s,
    )
    s = re.sub(r"(?i)\bсегодня\b|\bзавтра\b", "", s)

    # убрать группу (в разных форматах)
    variants = [
        group_key,
        group_key.upper(),
        "о-" + group_key,
        ("о-" + group_key).upper(),
        group_key.replace(" ", ""),
        group_key.replace(" ", "-"),
        ("о-" + group_key).replace(" ", ""),
        ("о-" + group_key).replace(" ", "-"),
    ]

    for v in variants:
        s = s.replace(v, "")

    return s.strip()
