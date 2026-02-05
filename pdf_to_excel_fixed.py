#!/usr/bin/env python3
"""
Конвертирует PDF расписание в Excel со стилем КМЭиПТ.
"""

import os
import re
import pdfplumber
import openpyxl
from copy import copy

SCHEDULES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schedules')
TEMPLATE_PATH = os.path.join(SCHEDULES_DIR, 'Ю 924_2 и 1125.xlsx')


def copy_cell_style(src_cell, dst_cell):
    if src_cell.font:
        dst_cell.font = copy(src_cell.font)
    if src_cell.border:
        dst_cell.border = copy(src_cell.border)
    if src_cell.fill:
        dst_cell.fill = copy(src_cell.fill)
    if src_cell.number_format:
        dst_cell.number_format = copy(src_cell.number_format)
    if src_cell.protection:
        dst_cell.protection = copy(src_cell.protection)
    if src_cell.alignment:
        dst_cell.alignment = copy(src_cell.alignment)


def parse_pdf_schedule(pdf_path):
    """Парсит PDF и возвращает данные расписания."""
    lessons = {}
    
    with pdfplumber.open(pdf_path) as pdf:
        all_rows = []
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                all_rows.extend(table)
        
        days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
        current_lesson = None
        lesson_rows = []
        
        for row in all_rows:
            if not row:
                continue
            
            first = str(row[0] or '').strip()
            
            if re.match(r'^\d+$', first):
                if current_lesson is not None and lesson_rows:
                    lessons[current_lesson] = process_lesson_rows(lesson_rows, days)
                
                current_lesson = int(first)
                lesson_rows = [row]
            elif current_lesson is not None:
                lesson_rows.append(row)
        
        if current_lesson is not None and lesson_rows:
            lessons[current_lesson] = process_lesson_rows(lesson_rows, days)
    
    return lessons


def process_lesson_rows(rows, days):
    """Обрабатывает строки одного занятия."""
    result = {'time': ''}
    
    if rows and len(rows[0]) > 1:
        result['time'] = str(rows[0][1] or '').replace('\n', ' ').strip()
    
    for day_idx, day_name in enumerate(days):
        subject_parts = []
        room_parts = []
        col_idx = 2 + day_idx * 2
        room_col_idx = 3 + day_idx * 2
        
        for row in rows:
            if col_idx < len(row):
                subj = str(row[col_idx] or '').strip()
                if subj:
                    subject_parts.append(subj)
            
            if room_col_idx < len(row):
                room = str(row[room_col_idx] or '').strip()
                if room:
                    room_parts.append(room)
        
        if subject_parts or room_parts:
            subject = ' '.join(subject_parts)
            room = ' '.join(room_parts)
            subject = re.sub(r'\s+', ' ', subject)
            room = re.sub(r'\s+', ' ', room)
            
            result[day_name] = {
                'subject': subject,
                'room': room
            }
    
    return result


def extract_group_info(pdf_path):
    """Извлекает группу и дату."""
    group = ""
    date_str = ""
    
    with pdfplumber.open(pdf_path) as pdf:
        text = ""
        for page in pdf.pages:
            text += page.extract_text() + "\n"
        
        m = re.search(r'группа\s+о-([А-Яа-яA-Za-z]+\s*\d{3,4}(?:/\d+)?)', text)
        if m:
            group = m.group(1).strip()
        
        m = re.search(r'со\s+(\d{1,2})\s+([а-я]+)\s+(\d{4})', text, re.I)
        if m:
            day, month, year = m.groups()
            months = {
                'января': '01', 'февраля': '02', 'марта': '03', 'апреля': '04',
                'мая': '05', 'июня': '06', 'июля': '07', 'августа': '08',
                'сентября': '09', 'октября': '10', 'ноября': '11', 'декабря': '12'
            }
            month_num = months.get(month.lower(), '01')
            date_str = f"{day}.{month_num}.{year}"
    
    return group, date_str


def create_excel(lessons_data, output_path, group_name, date_range):
    """Создает Excel со стилем шаблона."""
    template_wb = openpyxl.load_workbook(TEMPLATE_PATH)
    template_ws = template_wb.active
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "1"
    
    # Создаем словарь объединенных диапазонов
    merged_dict = {}
    for merged_range in template_ws.merged_cells.ranges:
        for row in range(merged_range.min_row, merged_range.max_row + 1):
            for col in range(merged_range.min_col, merged_range.max_col + 1):
                merged_dict[(row, col)] = (merged_range.min_row, merged_range.min_col)
    
    # Копируем данные и стили (только для не-объединенных или верхней левой ячейки)
    for row in template_ws.iter_rows():
        for cell in row:
            # Если ячейка часть объединенного диапазона - пропускаем (кроме верхней левой)
            if (cell.row, cell.column) in merged_dict:
                top_left = merged_dict[(cell.row, cell.column)]
                if (cell.row, cell.column) != top_left:
                    continue
            
            new_cell = ws.cell(row=cell.row, column=cell.column)
            new_cell.value = cell.value
            copy_cell_style(cell, new_cell)
    
    # Размеры
    for col_letter, col_dim in template_ws.column_dimensions.items():
        if col_dim.width:
            ws.column_dimensions[col_letter].width = col_dim.width
    
    for row_num, row_dim in template_ws.row_dimensions.items():
        if row_dim.height:
            ws.row_dimensions[row_num].height = row_dim.height
    
    # Обновляем заголовки
    ws['A5'] = f'Группа - о-{group_name}'
    if date_range:
        ws['A7'] = date_range
    
    # Заполняем данные (только в строку 11 - верхнюю левую ячейку объединенного диапазона)
    days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
    
    for lesson_num, data in lessons_data.items():
        # Все данные пишем в строку 11 (они растянутся на 11-16 через объединение)
        row = 11
        
        ws.cell(row=row, column=1, value=lesson_num)
        ws.cell(row=row, column=2, value=data.get('time', ''))
        
        for day_idx, day_name in enumerate(days):
            if day_name in data:
                subject_col = 3 + day_idx * 2
                room_col = 4 + day_idx * 2
                
                ws.cell(row=row, column=subject_col, value=data[day_name]['subject'])
                ws.cell(row=row, column=room_col, value=data[day_name]['room'])
    
    # Объединяем ячейки
    for merged_range in template_ws.merged_cells.ranges:
        ws.merge_cells(str(merged_range))
    
    wb.save(output_path)


def main():
    print("=" * 60)
    print("📊 Конвертация PDF → Excel (стиль КМЭиПТ)")
    print("=" * 60)
    
    if not os.path.exists(TEMPLATE_PATH):
        print(f"❌ Шаблон не найден: {TEMPLATE_PATH}")
        return
    
    for filename in os.listdir(SCHEDULES_DIR):
        if not filename.lower().endswith('.pdf'):
            continue
        
        pdf_path = os.path.join(SCHEDULES_DIR, filename)
        xlsx_name = os.path.splitext(filename)[0] + '.xlsx'
        output_path = os.path.join(SCHEDULES_DIR, xlsx_name)
        
        if os.path.exists(output_path):
            os.remove(output_path)
        
        print(f"\n📄 {filename}")
        
        try:
            group, date_str = extract_group_info(pdf_path)
            print(f"   Группа: {group}")
            print(f"   Дата: {date_str}")
            
            lessons = parse_pdf_schedule(pdf_path)
            print(f"   Занятий: {len(lessons)}")
            
            create_excel(lessons, output_path, group, date_str)
            print(f"   ✅ Сохранено: {xlsx_name}")
            
        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 60)


if __name__ == '__main__':
    main()
