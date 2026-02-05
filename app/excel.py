import datetime as dt
import os
from typing import Dict, List, Optional, Tuple

from openpyxl import load_workbook

from .settings import DAY_NAMES, RUS_DAYS

def _safe(v) -> str:
    if v is None:
        return ""
    s = str(v).strip()
    if s.lower() in ("-", "—", "none"):
        return ""
    return s

def format_last_updated(path: str) -> str:
    try:
        ts = os.path.getmtime(path)
        return dt.datetime.fromtimestamp(ts).strftime("%d.%m.%Y %H:%M")
    except Exception:
        return "неизвестно"

def find_table_header_row(sh) -> Optional[int]:
    for r in range(1, min(sh.max_row, 250) + 1):
        a = _safe(sh.cell(r, 1).value).lower()
        b = _safe(sh.cell(r, 2).value).lower()
        if a == "№" and "время" in b:
            return r
    return None

def find_day_columns(sh, header_row: int) -> Dict[int, Tuple[int, int]]:
    mapping: Dict[int, Tuple[int, int]] = {}
    for c in range(3, sh.max_column + 1):
        txt = _safe(sh.cell(header_row, c).value).lower()
        if not txt:
            continue
        for i, dn in enumerate(DAY_NAMES):
            if txt.startswith(dn):
                mapping[i] = (c, c + 1)
    return mapping

def find_lesson_blocks(sh, start_row: int) -> List[Tuple[int, int]]:
    starts = []
    for r in range(start_row, sh.max_row + 1):
        v = sh.cell(r, 1).value
        if isinstance(v, int) and 1 <= v <= 12:
            starts.append(r)
        elif isinstance(v, str) and v.strip().isdigit():
            n = int(v.strip())
            if 1 <= n <= 12:
                starts.append(r)

    blocks = []
    for idx, s in enumerate(starts):
        e = (starts[idx + 1] - 1) if idx + 1 < len(starts) else sh.max_row
        blocks.append((s, e))
    return blocks

def parse_day_from_excel(excel_path: str, weekday: int) -> List[Tuple[str, str, str]]:
    wb = load_workbook(excel_path, data_only=True)
    sh = wb.active

    header_row = find_table_header_row(sh)
    if not header_row:
        raise ValueError("Не нашёл шапку таблицы (№/Время).")

    day_cols = find_day_columns(sh, header_row)
    if weekday not in day_cols:
        return []

    subj_col, room_col = day_cols[weekday]
    data_start = header_row + 2
    blocks = find_lesson_blocks(sh, data_start)

    result = []
    for (rs, re_) in blocks:
        time = _safe(sh.cell(rs, 2).value)
        if not time:
            for rr in range(rs, min(re_, rs + 6) + 1):
                t2 = _safe(sh.cell(rr, 2).value)
                if t2:
                    time = t2
                    break

        lessons, rooms = [], []
        for rr in range(rs, re_ + 1):
            s = _safe(sh.cell(rr, subj_col).value)
            r = _safe(sh.cell(rr, room_col).value)
            if s and s.lower() != "(занятие)":
                lessons.append(s)
            if r and r.lower() != "(занятие)":
                rooms.append(r)

        def uniq(seq):
            out, seen = [], set()
            for x in seq:
                k = x.strip().lower()
                if k and k not in seen:
                    seen.add(k)
                    out.append(x)
            return out

        lessons = uniq(lessons)
        rooms = uniq(rooms)

        if lessons:
            result.append((time or "—", "\n".join(lessons), ", ".join(rooms)))

    return result

def excel_to_day_message(excel_path: str, day: dt.date, log=None) -> str:
    weekday = day.weekday()

    if weekday > 5:
        return f"🎉 <b>{RUS_DAYS[weekday]}</b> — пар нет. чилл 😴\n"

    if not os.path.exists(excel_path):
        return "⚠️ Файл расписания не найден."

    title = f"📌 <b>{RUS_DAYS[weekday]}, {day.strftime('%d.%m.%Y')}</b>\n"

    try:
        pairs = parse_day_from_excel(excel_path, weekday)
    except Exception as e:
        if log: log.exception("Excel parse error: %s", e)
        return title + f"\n⚠️ Не смог прочитать таблицу: <i>{e}</i>"

    if not pairs:
        msg = title + "\n✨ Пар нет, отдыхай. ✨\n"
        msg += f"\n<i>🔄 Обновлено: {format_last_updated(excel_path)}</i>\n"
        return msg

    msg = title
    for time, lesson, room in pairs:
        msg += f"\n🕒 <b>{time}</b>\n📖 {lesson}\n"
        if room:
            msg += f"🚪 <i>{room}</i>\n"

    msg += f"\n<i>🔄 Обновлено: {format_last_updated(excel_path)}</i>\n"
    return msg
