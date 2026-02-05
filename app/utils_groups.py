import re
from typing import Optional

LETTER_MAP = {
    "э": "Э",
    "п": "П",
    "л": "Л",
    "т": "Т",
    "ю": "Ю",
    "к": "К",
}

def normalize_group_key(raw: str) -> Optional[str]:
    """
    Для хранения / поиска / кэша
    ВСЕГДА: 'э 924/1' (нижний регистр)
    """
    if not raw:
        return None

    s = raw.lower().replace("ё", "е")

    m = re.search(r"(?:о\s*-\s*)?([а-яa-z])\s*([0-9]{3,4})\s*[\/ ]\s*([0-9]+)", s)
    if not m:
        return None

    letter = m.group(1)
    number = m.group(2)
    sub = m.group(3)

    return f"{letter} {number}/{sub}"


def pretty_group(group_key: str, keep_o_prefix: bool = True) -> str:
    """
    Для ВЫВОДА пользователю:
    'э 924/1' -> 'о-Э 924/1'
    """
    if not group_key:
        return ""

    m = re.match(r"^([а-яa-z])\s*([0-9]{3,4})\s*/\s*([0-9]+)$", group_key.lower())
    if not m:
        return group_key.upper()

    letter_raw = m.group(1)
    number = m.group(2)
    sub = m.group(3)

    letter = LETTER_MAP.get(letter_raw, letter_raw.upper())
    core = f"{letter} {number}/{sub}"

    return f"о-{core}" if keep_o_prefix else core
