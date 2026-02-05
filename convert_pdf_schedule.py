#!/usr/bin/env python3
"""
Конвертирует PDF расписание в Excel в формате КМЭиПТ.
Создает структуру как в оригинальных файлах.
"""

import os
import re
import pdfplumber
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from copy import copy

SCHEDULES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schedules')


def parse_schedule_pdf(pdf_path):
    """Парсит PDF расписание и возвращает структурированные данные."""
    
    data = {
        'group': '',
        'date_range': '',
        'schedule': {}  # day -> list of lessons
    }
    
    with pdfplumber.open(pdf_path) as pdf:
        full_text = ""
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                full_text += text + "\n"
        
        # Извлекаем группу
        group_match = re.search(r'группа\s+о-([А-Яа-яA-Za-z]+\s*\d{3,4}(?:/\d+)?)', full_text, re.I)
        if group_match:
            data['group'] = group_match.group(1).strip()
        
        # Извлекаем дату начала
        date_match = re.search(r'со\s+(\d{1,2})\s+([а-я]+)\s+(\d{4})', full_text, re.I)
        if date_match:
            day, month, year = date_match.groups()
            months = {
                'января': 1, 'февраля': 2, 'марта': 3, 'апреля': 4, 'мая': 5, 'июня': 6,
                'июля': 7, 'августа': 8, 'сентября': 9, 'октября': 10, 'ноября': 11, 'декабря': 12
            }
            month_num = months.get(month.lower(), 1)
            data['date_range'] = f"{day}.{month_num:02d}.{year}"
        
        # Извлекаем таблицу расписания
        all_tables = []
        for page in pdf.pages:
            tables = page.extract_tables({
                "vertical_strategy": "lines",
                "horizontal_strategy": "lines",
            })
            all_tables.extend(tables)
        
        # Обрабатываем таблицу
        if all_tables:
            schedule = parse_schedule_table(all_tables, full_text)
            data['schedule'] = schedule
    
    return data


def parse_schedule_table(tables, full_text):
    """Парсит таблицу расписания."""
    schedule = {
        'Понедельник': [],
        'Вторник': [],
        'Среда': [],
        'Четверг': [],
        'Пятница': [],
        'Суббота': []
    }
    
    days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
    
    for table in tables:
        if not table or len(table) < 3:
            continue
        
        # Ищем строки с номерами занятий
        for row in table:
            if not row or len(row) < 3:
                continue
            
            # Проверяем, является ли первая колонка номером занятия
            first_cell = str(row[0] or '').strip()
            if first_cell in ['1', '2', '3', '4', '5', '6', '7']:
                lesson_num = int(first_cell)
                time_str = str(row[1] or '').strip() if len(row) > 1 else ''
                
                # Для каждого дня недели
                for day_idx, day_name in enumerate(days):
                    # Колонка предмета и аудитории
                    col_idx = 2 + day_idx * 2
                    if col_idx < len(row):
                        subject = str(row[col_idx] or '').strip()
                        room = str(row[col_idx + 1] or '').strip() if col_idx + 1 < len(row) else ''
                        
                        if subject:
                            schedule[day_name].append({
                                'num': lesson_num,
                                'time': time_str,
                                'subject': subject,
                                'room': room
                            })
    
    return schedule


def create_schedule_excel(data, output_path, template_path=None):
    """Создает Excel файл в формате расписания."""
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Расписание"
    
    # Стили
    title_font = Font(name='Arial', size=11, bold=True)
    header_font = Font(name='Arial', size=10, bold=True)
    normal_font = Font(name='Arial', size=9)
    center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
    left_align = Alignment(horizontal='left', vertical='center', wrap_text=True)
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Заголовок
    ws['A1'] = '[Форма: Расписание текущей группы (недели)]'
    ws['A3'] = 'Расписание занятий для групп'
    ws['A5'] = f"Группа - о-{data['group']}"
    ws['A7'] = data['date_range']
    
    for row in [1, 3, 5, 7]:
        ws.merge_cells(f'A{row}:N{row}')
        cell = ws.cell(row=row, column=1)
        cell.font = title_font
        cell.alignment = center_align
    
    # Шапка таблицы
    header_row = 9
    headers = ['№', 'Время', 'Понедельник', '', 'Вторник', '', 'Среда', '', 
               'Четверг', '', 'Пятница', '', 'Суббота', '']
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col, value=header)
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
        cell.fill = PatternFill(start_color='C6E0B4', end_color='C6E0B4', fill_type='solid')
    
    # Подписи "Предмет" и "Ауд."
    subheader_row = 10
    subheaders = ['', '', 'Предмет, вид занятия', 'Ауд.'] * 6
    subheaders = ['', ''] + subheaders
    
    for col, header in enumerate(subheaders, 1):
        cell = ws.cell(row=subheader_row, column=col, value=header)
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
        cell.fill = PatternFill(start_color='C6E0B4', end_color='C6E0B4', fill_type='solid')
    
    # Объединяем ячейки заголовков дней
    days = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
    for i, day in enumerate(days):
        start_col = 3 + i * 2
        ws.merge_cells(start_row=header_row, start_column=start_col, 
                      end_row=header_row, end_column=start_col + 1)
    
    # Заполняем расписание
    days_map = {
        'Понедельник': 3,
        'Вторник': 5,
        'Среда': 7,
        'Четверг': 9,
        'Пятница': 11,
        'Суббота': 13
    }
    
    # Собираем все занятия
    all_lessons = {}
    for day_name, lessons in data['schedule'].items():
        for lesson in lessons:
            num = lesson['num']
            if num not in all_lessons:
                all_lessons[num] = {}
            all_lessons[num][day_name] = lesson
    
    # Записываем строки
    row = 11
    for lesson_num in sorted(all_lessons.keys()):
        lesson_data = all_lessons[lesson_num]
        
        # Номер и время из первого доступного дня
        first_lesson = list(lesson_data.values())[0] if lesson_data else {}
        
        ws.cell(row=row, column=1, value=lesson_num).border = thin_border
        ws.cell(row=row, column=1).alignment = center_align
        
        time_val = first_lesson.get('time', '')
        ws.cell(row=row, column=2, value=time_val).border = thin_border
        ws.cell(row=row, column=2).alignment = center_align
        
        # Данные по дням
        for day_name, col_start in days_map.items():
            if day_name in lesson_data:
                lesson = lesson_data[day_name]
                subject = lesson.get('subject', '')
                room = lesson.get('room', '')
            else:
                subject = ''
                room = ''
            
            ws.cell(row=row, column=col_start, value=subject).border = thin_border
            ws.cell(row=row, column=col_start).alignment = left_align
            ws.cell(row=row, column=col_start).font = normal_font
            
            ws.cell(row=row, column=col_start + 1, value=room).border = thin_border
            ws.cell(row=row, column=col_start + 1).alignment = center_align
            ws.cell(row=row, column=col_start + 1).font = normal_font
        
        row += 1
    
    # Настройка ширины колонок
    ws.column_dimensions['A'].width = 4
    ws.column_dimensions['B'].width = 12
    for col in ['C', 'E', 'G', 'I', 'K', 'M']:
        ws.column_dimensions[col].width = 35
    for col in ['D', 'F', 'H', 'J', 'L', 'N']:
        ws.column_dimensions[col].width = 8
    
    # Сохраняем
    wb.save(output_path)
    return output_path


def convert_pdf_files():
    """Конвертирует все PDF файлы в папке schedules."""
    
    print("=" * 60)
    print("📊 Конвертация PDF → Excel (формат КМЭиПТ)")
    print("=" * 60)
    
    converted = []
    
    for filename in os.listdir(SCHEDULES_DIR):
        if not filename.lower().endswith('.pdf'):
            continue
        
        pdf_path = os.path.join(SCHEDULES_DIR, filename)
        xlsx_name = os.path.splitext(filename)[0] + '.xlsx'
        output_path = os.path.join(SCHEDULES_DIR, xlsx_name)
        
        print(f"\n📄 {filename}")
        
        try:
            # Парсим PDF
            data = parse_schedule_pdf(pdf_path)
            
            if not data['group']:
                print(f"   ⚠️ Не удалось определить группу")
                continue
            
            print(f"   👥 Группа: {data['group']}")
            print(f"   📅 Дата: {data['date_range']}")
            
            # Создаем Excel
            create_schedule_excel(data, output_path)
            converted.append((filename, output_path, data['group']))
            print(f"   ✅ Сохранено: {xlsx_name}")
            
        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
            import traceback
            traceback.print_exc()
    
    print()
    print("=" * 60)
    if converted:
        print(f"✅ Конвертировано: {len(converted)} файлов")
        for pdf, xlsx, group in converted:
            print(f"   {pdf} → {os.path.basename(xlsx)} ({group})")
    else:
        print("⚠️ Не найдено PDF для конвертации")
    print("=" * 60)
    
    return converted


if __name__ == '__main__':
    convert_pdf_files()
