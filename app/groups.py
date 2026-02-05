import json
import re
import os
from typing import Dict, Optional

# =========================
# STORAGE
# =========================
GROUPS: Dict[str, Dict[str, str]] = {}
ALIASES: Dict[str, str] = {}

# =========================
# NORMALIZE
# =========================
def norm_for_match(s: str) -> str:
    """
    Публичная функция нормализации (ИМЕННО ЭТА нужна parsing.py)
    """
    s = (s or "").strip().lower()
    s = s.replace("ё", "е")
    s = s.replace("_", "/")
    s = s.replace("—", "-").replace("–", "-")
    s = re.sub(r"[^a-zа-я0-9/]+", "", s)
    return s


# =========================
# GROUP DETECT FROM FILE
# =========================
def guess_group_from_filename(filename: str) -> Optional[str]:
    base = os.path.splitext(os.path.basename(filename))[0].strip()

    # Э 924_1 / Э 924-1 / Э 924 1 / П 1125 / П 925 1
    # Сначала пробуем формат с подгруппой через пробел: "П 925 1"
    m = re.match(
        r"^\s*([A-Za-zА-Яа-яЁё]+)\s+([0-9]{3,4})\s+([0-9]+)\b",
        base,
    )
    if m:
        letters = m.group(1).lower()
        num = m.group(2)
        sub = m.group(3)
        # Для групп 1123, 1124, 1125 подгрупп нет
        if num in ['1123', '1124', '1125']:
            return f"{letters} {num}"
        return f"{letters} {num}/{sub}"
    
    # Формат с подгруппой через _ или -: "П 924_1", "П 924-1"
    m = re.match(
        r"^\s*([A-Za-zА-Яа-яЁё]+)\s+([0-9]{3,4})[_\-]([0-9]+)\b",
        base,
    )
    if m:
        letters = m.group(1).lower()
        num = m.group(2)
        sub = m.group(3)
        # Для групп 1123, 1124, 1125 подгрупп нет
        if num in ['1123', '1124', '1125']:
            return f"{letters} {num}"
        return f"{letters} {num}/{sub}"
    
    # Формат без подгруппы: "П 1125"
    m = re.match(
        r"^\s*([A-Za-zА-Яа-яЁё]+)\s+([0-9]{3,4})\b",
        base,
    )
    if m:
        letters = m.group(1).lower()
        num = m.group(2)
        return f"{letters} {num}"
    
    return None


# =========================
# SCAN SCHEDULES DIR
# =========================
def refresh_groups(schedules_dir: str) -> None:
    GROUPS.clear()
    ALIASES.clear()

    os.makedirs(schedules_dir, exist_ok=True)

    for name in os.listdir(schedules_dir):
        if not name.lower().endswith(".xlsx"):
            continue

        group_key = guess_group_from_filename(name)
        if not group_key:
            continue

        key = group_key.lower()
        excel_path = os.path.join(schedules_dir, name)
        GROUPS[key] = {"excel_path": excel_path}

        variants = {
            group_key,
            group_key.replace(" ", ""),
            group_key.replace(" ", "-"),
            "о-" + group_key,
            ("о-" + group_key).replace(" ", ""),
            ("о-" + group_key).replace(" ", "-"),
            "о" + group_key.replace(" ", ""),
        }

        for v in variants:
            ALIASES[norm_for_match(v)] = key


# =========================
# RESOLVE FROM TEXT
# =========================
def resolve_group(text: str) -> Optional[str]:
    return ALIASES.get(norm_for_match(text))

def export_groups_json(out_path: str) -> int:
    """
    Пишет список групп для WebApp:
    [{"key":"э 924/1","title":"Э 924/1"}, ...]
    """
    def titleize(k: str) -> str:
        # Сначала пробуем формат с подгруппой
        m = re.match(r"^([a-zа-яё]+)\s*([0-9]{3,4})\s*/\s*([0-9]+)$", (k or "").strip(), re.I)
        if m:
            return f"{m.group(1).upper()} {m.group(2)}/{m.group(3)}"
        # Формат без подгруппы (1123, 1124, 1125)
        m = re.match(r"^([a-zа-яё]+)\s*([0-9]{3,4})$", (k or "").strip(), re.I)
        if m:
            return f"{m.group(1).upper()} {m.group(2)}"
        return (k or "").upper()

    items = [{"key": k, "title": titleize(k)} for k in sorted(GROUPS.keys())]
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    return len(items)