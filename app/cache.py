import datetime as dt
import json
import os
from typing import Any, Dict, List, Optional

from .settings import CACHE_DIR, CACHE_INDEX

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
    path = cache_path_for(group_key, date_iso)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(cleaned_text.strip() + "\n")
    os.replace(tmp, path)

    rec = {
        "created_at": dt.datetime.now().isoformat(timespec="seconds"),
        "group_key": group_key,
        "date_iso": date_iso,
        "preview": cleaned_text.strip()[:500],
        **meta
    }
    with open(CACHE_INDEX, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def cache_get_change(group_key: str, date_iso: str) -> Optional[str]:
    path = cache_path_for(group_key, date_iso)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip() or None
    except Exception:
        return None

def cache_last_changes(limit: int = 3) -> List[Dict[str, Any]]:
    if not os.path.exists(CACHE_INDEX):
        return []
    try:
        with open(CACHE_INDEX, "r", encoding="utf-8") as f:
            lines = [ln.strip() for ln in f.readlines() if ln.strip()]
        last = lines[-limit:][::-1]
        out: List[Dict[str, Any]] = []
        for ln in last:
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
        return out
    except Exception:
        return []
