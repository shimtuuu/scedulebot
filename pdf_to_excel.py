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
    """Копирует стиль."""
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


def extract_schedule_from_pdf(pdf_path):
    """Извлекает данные расписания из PDF."""
    # Занятия: {номер: {время, дни}}
    lessons = {}
    
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            
            for table in tables:
                if not table:
                    continue
                
                # Ищем строки с номерами занятий
                i = 0
                while i < len(table):
                    row = table[i]
                    if not row:
                        i += 1
                        continue
                    
                    # Проверяем, начинается ли строка с номера
                    first = str(row[0] or '').strip()
                    match = re.match(r'^(\d+)$', first)
                    
                    if match:
                        lesson_num = int(match.group(1))
                        lessons[lesson_num] = {
                            'time': str(row[1] or '').replace('\n', ' ').strip(),
                            'days': {}
                        }
                        
                        # Дни недели: начиная с колонки 2
                        days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
                        
                        for day_idx, day_name in enumerate(days):
                            subject_parts = []
                            room_parts = []
                            
                            col_idx = 2 + day_idx * 2
                            
                            # Собираем все части для этого дня (текущая и следующие строки)
                            j = i
                            while j < len(table):
                                check_row = table[j]
                                if not check_row or len(check_row) <= col_idx:
                                    j += 1
                                    continue
                                
                                # Если это новое занятие и не первая строка
                                if j > i and str(check_row[0] or '').strip().isdigit():
                                    break
                                
                                subject_cell = str(check_row[col_idx] or '').strip()
                                room_cell = str(check_row[col_idx + 1] or '').strip() if col_idx + 1 < len(check_row) else ''
                                
                                if subject_cell:
                                    subject_parts.append(subject_cell)
                                if room_cell:
                                    room_parts.append(room_cell)
                                
                                j += 1
                            
                            # Объединяем части
                            if subject_parts or room_parts:
                                subject = '\n'.join(subject_parts)
                                room = '\n'.join(room_parts)
                                
                                # Убираем разрывы слов, добавляя пробел
                                subject = re.sub(r'(\w)\n(\w)', r'\1 \2', subject)
                                subject = subject.replace('\n\n', '\n')
                                room = room.replace('\n', ' ')
                                
                                lessons[lesson_num]['days'][day_name] = {
                                    'subject': subject,
                                    'room': room
                                }
                    
                    i += 1
    
    return lessons


def extract_group_info(pdf_path):
    """Извлекает группу и дату."""
    group = ""
    date_str = ""
    
    with pdfplumber.open(pdf_path) as pdf:
        text = ""
        for page in pdf.pages:
            text += page.extract_text() + "\n"
        
        # Группа
        m = re.search(r'группа\s+о-([А-Яа-яA-Za-z]+\s*\d{3,4}(?:/\d+)?)', text)
        if m:
            group = m.group(1).strip()
        
        # Дата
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
    # Загружаем шаблон
    template_wb = openpyxl.load_workbook(TEMPLATE_PATH)
    template_ws = template_wb.active
    
    # Создаем новую книгу
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "1"
    
    # Сначала разъединяем все ячейки и копируем данные и стили
    for merged_range in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(merged_range))
    
    for row in template_ws.iter_rows():
        for cell in row:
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
    
    # Обновляем заголовок и дату
    ws['A5'] = f'Группа - о-{group_name}'
    if date_range:
        ws['A7'] = date_range
    
    # Заполняем данные расписания
    # Строки: 11=№1, 12=№2, 13=№3, 14=№4, 15=№5, 16=№6
    row_map = {1: 11, 2: 12, 3: 13, 4: 14, 5: 15, 6: 16}
    days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
    
    for lesson_num, data in lessons_data.items():
        if lesson_num not in row_map:
            continue
        
        row = row_map[lesson_num]
        
        # Номер и время
        ws.cell(row=row, column=1, value=lesson_num)
        if data['time']:
            ws.cell(row=row, column=2, value=data['time'])
        
        # Дни
        for day_idx, day_name in enumerate(days):
            if day_name in data['days']:
                subject_col = 3 + day_idx * 2  # C, E, G...
                room_col = 4 + day_idx * 2     # D, F, H...
                
                ws.cell(row=row, column=subject_col, value=data['days'][day_name]['subject'])
                ws.cell(row=row, column=room_col, value=data['days'][day_name]['room'])
    
    # Снова объединяем ячейки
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
            
            lessons = extract_schedule_from_pdf(pdf_path)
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
