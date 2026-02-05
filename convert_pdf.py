#!/usr/bin/env python3
"""
Конвертирует PDF расписание в Excel.
Объединяет разорванные строки и создает правильную структуру.
"""

import os
import re
import pdfplumber
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter

SCHEDULES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schedules')


def extract_pdf_data(pdf_path):
    """Извлекает данные из PDF, объединяя разорванные строки."""
    
    all_rows = []
    
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages):
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    # Заменяем None на пустую строку
                    row = [str(cell).strip() if cell else "" for cell in row]
                    all_rows.append(row)
    
    return all_rows


def merge_continued_rows(rows):
    """Объединяет строки, которые являются продолжением предыдущих."""
    
    merged = []
    current_row = None
    
    for row in rows:
        # Проверяем, является ли строка заголовком (есть "№", "Время", дни недели)
        is_header = any(day in str(cell) for cell in row for day in ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота'])
        
        # Проверяем, является ли строка подзаголовком (есть "Предмет")
        is_subheader = 'Предмет' in str(row[2]) if len(row) > 2 else False
        
        # Проверяем, является ли строка номером занятия (первая ячейка - цифра)
        is_lesson_num = re.match(r'^\d+$', str(row[0]).strip()) if row else False
        
        # Проверяем, является ли строка временем
        is_time = re.match(r'\d{1,2}[:\.]\d{2}', str(row[1])) if len(row) > 1 else False
        
        if is_header or is_subheader:
            # Это заголовок - добавляем как есть
            merged.append(row)
            current_row = None
        elif is_lesson_num:
            # Новое занятие
            current_row = list(row)
            merged.append(current_row)
        elif current_row is not None:
            # Продолжение текущего занятия - объединяем
            for i in range(len(row)):
                if i < len(current_row) and row[i]:
                    current_row[i] = (current_row[i] + "\n" + row[i]).strip()
    
    return merged


def clean_cell_text(text):
    """Очищает текст ячейки."""
    if not text:
        return ""
    # Убираем лишние переносы
    text = re.sub(r'\n+', '\n', text)
    # Убираем переносы внутри слов
    text = re.sub(r'(\w)\n(\w)', r'\1\2', text)
    return text.strip()


def create_excel_schedule(merged_rows, output_path, group_name):
    """Создает Excel файл с расписанием."""
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Расписание"
    
    # Стили
    header_fill = PatternFill(start_color='C6E0B4', end_color='C6E0B4', fill_type='solid')
    header_font = Font(bold=True, size=10)
    border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )
    center = Alignment(horizontal='center', vertical='center', wrap_text=True)
    left = Alignment(horizontal='left', vertical='center', wrap_text=True)
    
    # Заголовок файла
    ws['A1'] = '[Форма: Расписание текущей группы (недели)]'
    ws.merge_cells('A1:N1')
    ws['A3'] = 'Расписание занятий для групп'
    ws.merge_cells('A3:N3')
    ws['A5'] = f'Группа - о-{group_name}'
    ws.merge_cells('A5:N5')
    
    for row_num in [1, 3, 5]:
        cell = ws.cell(row=row_num, column=1)
        cell.font = Font(bold=True, size=11)
        cell.alignment = center
    
    # Начинаем таблицу с row 9
    start_row = 9
    
    # Заголовки дней
    days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
    
    # Заголовок таблицы
    ws.cell(row=start_row, column=1, value='№')
    ws.cell(row=start_row, column=2, value='Время')
    
    for i, day in enumerate(days):
        col = 3 + i * 2
        ws.cell(row=start_row, column=col, value=day)
        ws.merge_cells(start_row=start_row, start_column=col, end_row=start_row, end_column=col+1)
    
    # Применяем стили к заголовку
    for col in range(1, 15):
        cell = ws.cell(row=start_row, column=col)
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = center
    
    # Подзаголовки
    sub_row = start_row + 1
    ws.cell(row=sub_row, column=1, value='')
    ws.cell(row=sub_row, column=2, value='')
    
    for i in range(6):
        col = 3 + i * 2
        ws.cell(row=sub_row, column=col, value='Предмет, вид занятия')
        ws.cell(row=sub_row, column=col+1, value='Ауд.')
    
    for col in range(1, 15):
        cell = ws.cell(row=sub_row, column=col)
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = center
    
    # Заполняем данные
    data_row = sub_row + 1
    
    for row in merged_rows:
        if not row or len(row) < 3:
            continue
        
        # Проверяем, является ли строка данными занятия (начинается с цифры)
        num_match = re.match(r'^(\d+)$', str(row[0]).strip())
        if not num_match:
            continue
        
        lesson_num = num_match.group(1)
        time_str = str(row[1]).replace('\n', ' ').strip() if len(row) > 1 else ''
        
        # Записываем номер и время
        ws.cell(row=data_row, column=1, value=int(lesson_num))
        ws.cell(row=data_row, column=2, value=time_str)
        
        # Данные по дням (колонки 2-13 - предметы и аудитории)
        for day_idx in range(6):
            src_col = 2 + day_idx * 2  # в PDF
            dst_col = 3 + day_idx * 2  # в Excel (предмет)
            
            if src_col < len(row):
                subject = clean_cell_text(row[src_col])
            else:
                subject = ''
            
            if src_col + 1 < len(row):
                room = clean_cell_text(row[src_col + 1])
            else:
                room = ''
            
            ws.cell(row=data_row, column=dst_col, value=subject)
            ws.cell(row=data_row, column=dst_col+1, value=room)
        
        # Применяем стили
        for col in range(1, 15):
            cell = ws.cell(row=data_row, column=col)
            cell.border = border
            cell.alignment = left if col % 2 == 1 and col > 2 else center
            cell.font = Font(size=9)
        
        data_row += 1
    
    # Ширина колонок
    ws.column_dimensions['A'].width = 4
    ws.column_dimensions['B'].width = 12
    for i in range(6):
        col_letter = get_column_letter(3 + i * 2)
        col_letter2 = get_column_letter(4 + i * 2)
        ws.column_dimensions[col_letter].width = 35
        ws.column_dimensions[col_letter2].width = 10
    
    # Высота строк
    for row in range(start_row, data_row):
        ws.row_dimensions[row].height = 60
    
    wb.save(output_path)


def extract_group_name(filename):
    """Извлекает название группы из имени файла."""
    base = os.path.splitext(os.path.basename(filename))[0]
    # П 924_1 -> П 924/1, П 1125 -> П 1125
    m = re.match(r'([А-Яа-яA-Za-z]+)\s*(\d{3,4})(?:[_\-]?(\d+))?', base)
    if m:
        letter, num, sub = m.groups()
        if sub:
            return f"{letter} {num}/{sub}"
        return f"{letter} {num}"
    return base


def main():
    print("=" * 60)
    print("📊 Конвертация PDF → Excel")
    print("=" * 60)
    
    for filename in os.listdir(SCHEDULES_DIR):
        if not filename.lower().endswith('.pdf'):
            continue
        
        pdf_path = os.path.join(SCHEDULES_DIR, filename)
        xlsx_name = os.path.splitext(filename)[0] + '.xlsx'
        output_path = os.path.join(SCHEDULES_DIR, xlsx_name)
        
        # Удаляем старый xlsx если есть
        if os.path.exists(output_path):
            os.remove(output_path)
        
        print(f"\n📄 {filename}")
        
        try:
            # Извлекаем данные
            rows = extract_pdf_data(pdf_path)
            print(f"   Извлечено строк: {len(rows)}")
            
            # Объединяем продолжения
            merged = merge_continued_rows(rows)
            print(f"   После объединения: {len(merged)}")
            
            # Определяем группу
            group_name = extract_group_name(filename)
            print(f"   Группа: {group_name}")
            
            # Создаем Excel
            create_excel_schedule(merged, output_path, group_name)
            print(f"   ✅ Сохранено: {xlsx_name}")
            
        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 60)


if __name__ == '__main__':
    main()
