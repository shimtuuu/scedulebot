#!/usr/bin/env python3
"""
Конвертирует PDF в Excel, копируя стиль из оригинального файла КМЭиПТ.
"""

import os
import re
import pdfplumber
import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from copy import copy

SCHEDULES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schedules')
TEMPLATE_PATH = os.path.join(SCHEDULES_DIR, 'Ю 924_2 и 1125.xlsx')


def copy_cell_style(src_cell, dst_cell):
    """Копирует стиль из одной ячейки в другую."""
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


def extract_pdf_schedule(pdf_path):
    """Извлекает данные расписания из PDF."""
    lessons = {}  # {номер: {день: {subject, room}}}
    
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                # Обрабатываем таблицу
                current_lesson = None
                
                for row in table:
                    if not row or len(row) < 3:
                        continue
                    
                    # Проверяем, начинается ли строка с номера занятия
                    first = str(row[0] or '').strip()
                    if re.match(r'^\d+$', first):
                        current_lesson = int(first)
                        if current_lesson not in lessons:
                            lessons[current_lesson] = {}
                        
                        # Время
                        time = str(row[1] or '').replace('\n', ' ').strip()
                        lessons[current_lesson]['time'] = time
                        
                        # Дни недели (начиная с колонки 2)
                        days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
                        for day_idx, day_name in enumerate(days):
                            col_idx = 2 + day_idx * 2
                            if col_idx < len(row):
                                subject = str(row[col_idx] or '').strip()
                                room = str(row[col_idx + 1] or '').strip() if col_idx + 1 < len(row) else ''
                                
                                # Очищаем переносы строк
                                subject = re.sub(r'\n+', '\n', subject)
                                
                                if subject or room:
                                    lessons[current_lesson][day_name] = {
                                        'subject': subject,
                                        'room': room
                                    }
    
    return lessons


def create_schedule_excel(lessons_data, output_path, group_name, date_range=""):
    """Создает Excel, копируя стиль из шаблона."""
    
    # Загружаем шаблон
    template_wb = openpyxl.load_workbook(TEMPLATE_PATH)
    template_ws = template_wb.active
    
    # Создаем новую книгу
    wb = Workbook()
    ws = wb.active
    ws.title = "1"
    
    # Копируем объединенные ячейки
    for merged_range in template_ws.merged_cells.ranges:
        ws.merge_cells(str(merged_range))
    
    # Копируем размеры колонок
    for col_letter, col_dim in template_ws.column_dimensions.items():
        if col_dim.width:
            ws.column_dimensions[col_letter].width = col_dim.width
    
    # Копируем высоту строк
    for row_num, row_dim in template_ws.row_dimensions.items():
        if row_dim.height:
            ws.row_dimensions[row_num].height = row_dim.height
    
    # Копируем все ячейки с данными шаблона
    for row in template_ws.iter_rows():
        for cell in row:
            new_cell = ws.cell(row=cell.row, column=cell.column, value=cell.value)
            copy_cell_style(cell, new_cell)
    
    # Обновляем заголовок с группой
    ws['A5'] = f'Группа - о-{group_name}'
    
    # Обновляем дату
    if date_range:
        ws['A7'] = date_range
    
    # Заполняем данные расписания
    days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
    
    # Словарь для поиска строки по номеру занятия
    # Строки занятий начинаются с 11 (№1), 12 (№2), 13 (№3) и т.д.
    lesson_rows = {
        1: 11, 2: 12, 3: 13, 4: 14, 5: 15, 6: 16,
        7: 19, 8: 20  # если есть
    }
    
    for lesson_num, lesson_data in lessons_data.items():
        if lesson_num not in lesson_rows:
            continue
        
        row = lesson_rows[lesson_num]
        
        # Заполняем время
        if 'time' in lesson_data:
            ws.cell(row=row, column=2, value=lesson_data['time'])
        
        # Заполняем дни
        for day_idx, day_name in enumerate(days):
            if day_name in lesson_data:
                subject_col = 3 + day_idx * 2  # C, E, G, I, K, M
                room_col = 4 + day_idx * 2     # D, F, H, J, L, N
                
                subject = lesson_data[day_name]['subject']
                room = lesson_data[day_name]['room']
                
                ws.cell(row=row, column=subject_col, value=subject)
                ws.cell(row=row, column=room_col, value=room)
    
    # Сохраняем
    wb.save(output_path)


def extract_group_info(pdf_path):
    """Извлекает название группы и дату из PDF."""
    group = ""
    date_str = ""
    
    with pdfplumber.open(pdf_path) as pdf:
        text = ""
        for page in pdf.pages:
            text += page.extract_text() + "\n"
        
        # Ищем группу
        m = re.search(r'группа\s+о-([А-Яа-яA-Za-z]+\s*\d{3,4}(?:/\d+)?)', text)
        if m:
            group = m.group(1).strip()
        
        # Ищем дату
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


def main():
    print("=" * 60)
    print("📊 Конвертация PDF → Excel (со стилем КМЭиПТ)")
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
        
        # Удаляем старый xlsx
        if os.path.exists(output_path):
            os.remove(output_path)
        
        print(f"\n📄 {filename}")
        
        try:
            # Извлекаем информацию
            group, date_str = extract_group_info(pdf_path)
            print(f"   Группа: {group}")
            print(f"   Дата: {date_str}")
            
            # Извлекаем расписание
            lessons = extract_pdf_schedule(pdf_path)
            print(f"   Занятий: {len(lessons)}")
            
            # Создаем Excel
            create_schedule_excel(lessons, output_path, group, date_str)
            print(f"   ✅ Сохранено: {xlsx_name}")
            
        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 60)


if __name__ == '__main__':
    main()
