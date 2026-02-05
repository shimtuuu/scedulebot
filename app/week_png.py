# app/week_png.py
import os
from typing import Optional, Dict, Any, Tuple, List

from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont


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
        import datetime as dt
        return dt.datetime.fromtimestamp(ts).strftime("%d.%m.%Y %H:%M")
    except Exception:
        return "неизвестно"


def get_png_path(excel_path: str) -> str:
    base, _ = os.path.splitext(excel_path)
    return base + ".png"


def should_regen_png(excel_path: str, png_path: str) -> bool:
    if not os.path.exists(png_path):
        return True
    try:
        return os.path.getmtime(excel_path) > os.path.getmtime(png_path)
    except Exception:
        return True


def _get_font(size: int):
    for name in ["arial.ttf", "calibri.ttf"]:
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> List[str]:
    text = (text or "").strip()
    if not text:
        return [""]

    parts = []
    for chunk in text.splitlines():
        chunk = chunk.strip()
        if not chunk:
            parts.append("")
            continue
        words = chunk.split()
        cur = ""
        for w in words:
            test = (cur + " " + w).strip()
            if draw.textlength(test, font=font) <= max_w:
                cur = test
            else:
                if cur:
                    parts.append(cur)
                cur = w
        if cur:
            parts.append(cur)
    return parts or [""]


def find_table_header_row(sh) -> Optional[int]:
    for r in range(1, min(sh.max_row, 250) + 1):
        a = _safe(sh.cell(r, 1).value).lower()
        b = _safe(sh.cell(r, 2).value).lower()
        if a == "№" and "время" in b:
            return r
    return None


def find_table_bounds(sh, header_row: int) -> Tuple[int, int, int, int]:
    c1, c2 = 1, 14
    r1 = header_row
    r2 = header_row
    empty_streak = 0

    for r in range(header_row, sh.max_row + 1):
        has_any = False
        for c in range(c1, c2 + 1):
            if _safe(sh.cell(r, c).value):
                has_any = True
                break
        if has_any:
            r2 = r
            empty_streak = 0
        else:
            empty_streak += 1
            if empty_streak >= 3:
                break

    return r1, r2, c1, c2


def render_week_png_from_excel(excel_path: str, out_png: str):
    wb = load_workbook(excel_path, data_only=True)
    sh = wb.active

    header_row = find_table_header_row(sh)
    if not header_row:
        raise ValueError("Не нашёл строку шапки таблицы (№/Время).")

    r1, r2, c1, c2 = find_table_bounds(sh, header_row)

    merged_map: Dict[Tuple[int, int], Tuple[int, int, int, int]] = {}
    for rng in sh.merged_cells.ranges:
        mr1, mc1, mr2_, mc2_ = rng.min_row, rng.min_col, rng.max_row, rng.max_col
        if mr2_ < r1 or mr1 > r2 or mc2_ < c1 or mc1 > c2:
            continue
        for rr in range(mr1, mr2_ + 1):
            for cc in range(mc1, mc2_ + 1):
                merged_map[(rr, cc)] = (mr1, mc1, mr2_, mc2_)

    def get_cell_text(r: int, c: int) -> str:
        if (r, c) in merged_map:
            mr1_, mc1_, _, _ = merged_map[(r, c)]
            return _safe(sh.cell(mr1_, mc1_).value)
        return _safe(sh.cell(r, c).value)

    col_widths = []
    for ci in range(c1, c2 + 1):
        if ci == 1:
            col_widths.append(60)
        elif ci == 2:
            col_widths.append(150)
        else:
            col_widths.append(310 if (ci - 3) % 2 == 0 else 110)

    pad = 14
    font_head = _get_font(18)
    font_cell = _get_font(16)

    def x_of_col(ci: int) -> int:
        x = pad
        for c in range(c1, ci):
            x += col_widths[c - c1]
        return x

    dummy_img = Image.new("RGB", (1000, 1000), "white")
    dummy_draw = ImageDraw.Draw(dummy_img)

    row_heights = []
    for r in range(r1, r2 + 1):
        rr_index = r - r1
        is_head = rr_index in (0, 1)
        font = font_head if is_head else font_cell
        base_h = 52 if is_head else 44

        max_lines = 1
        for c in range(c1, c2 + 1):
            if (r, c) in merged_map:
                mr1_, mc1_, _, _ = merged_map[(r, c)]
                if not (mr1_ == r and mc1_ == c):
                    continue

            w = col_widths[c - c1]
            if (r, c) in merged_map:
                mr1_, mc1_, _, mc2_ = merged_map[(r, c)]
                w = sum(col_widths[cc - c1] for cc in range(mc1_, mc2_ + 1))

            txt = get_cell_text(r, c)
            lines = _wrap(dummy_draw, txt, font, max(50, w - 16))
            max_lines = max(max_lines, len(lines))

        line_h = 22 if is_head else 20
        row_heights.append(base_h + (max_lines - 1) * line_h)

    def y_of_row(r: int) -> int:
        y = pad
        for rr in range(r1, r):
            y += row_heights[rr - r1]
        return y

    W = sum(col_widths) + pad * 2
    H = sum(row_heights) + pad * 2

    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)

    drawn_merges = set()

    for r in range(r1, r2 + 1):
        rr_index = r - r1
        is_head = rr_index in (0, 1)
        font = font_head if is_head else font_cell
        bg = (235, 235, 235) if is_head else (255, 255, 255)

        for c in range(c1, c2 + 1):
            if (r, c) in merged_map:
                mr1_, mc1_, mr2_, mc2_ = merged_map[(r, c)]
                if not (mr1_ == r and mc1_ == c):
                    continue
                key = (mr1_, mc1_, mr2_, mc2_)
                if key in drawn_merges:
                    continue
                drawn_merges.add(key)

                x = x_of_col(mc1_)
                y = y_of_row(mr1_)
                w = sum(col_widths[cc - c1] for cc in range(mc1_, mc2_ + 1))
                h = sum(row_heights[rr - r1] for rr in range(mr1_, mr2_ + 1))
                txt = get_cell_text(mr1_, mc1_)
                col_for_align = mc1_
            else:
                x = x_of_col(c)
                y = y_of_row(r)
                w = col_widths[c - c1]
                h = row_heights[r - r1]
                txt = get_cell_text(r, c)
                col_for_align = c

            draw.rectangle([x, y, x + w, y + h], fill=bg, outline="black", width=1)

            lines = _wrap(draw, txt, font, max(50, w - 16))
            line_h = 22 if is_head else 20
            total_h = len(lines) * line_h
            ty = y + (h - total_h) / 2

            for line in lines:
                if is_head:
                    tx = x + (w - draw.textlength(line, font=font)) / 2
                else:
                    if col_for_align in (1, 2):
                        tx = x + (w - draw.textlength(line, font=font)) / 2
                    else:
                        is_subject = ((col_for_align - 3) % 2 == 0)
                        tx = x + 10 if is_subject else x + (w - draw.textlength(line, font=font)) / 2

                draw.text((tx, ty), line, font=font, fill="black")
                ty += line_h

    os.makedirs(os.path.dirname(out_png) or ".", exist_ok=True)
    img.save(out_png, "PNG")


def optimize_png_for_telegram(png_path: str, max_side: int = 1600) -> str:
    try:
        img = Image.open(png_path)
        w, h = img.size
        mx = max(w, h)
        if mx <= max_side:
            return png_path
        scale = max_side / mx
        nw = max(1, int(w * scale))
        nh = max(1, int(h * scale))
        img = img.resize((nw, nh), Image.LANCZOS)
        opt_path = png_path.replace(".png", "_tg.png")
        img.save(opt_path, "PNG", optimize=True)
        return opt_path
    except Exception:
        return png_path
