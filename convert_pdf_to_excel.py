#!/usr/bin/env python3
"""
Конвертирует PDF файлы расписаний в Excel (.xlsx).
Извлекает таблицы из PDF и сохраняет в формате Excel.
"""

import os
import sys
import re
import pdfplumber
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows

SCHEDULES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schedules')


def extract_schedule_from_pdf(pdf_path):
    """
    Извлекает расписание из PDF файла.
    Возвращает список таблиц (каждая таблица - список строк).
    """
    tables = []
    
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            # Извлекаем таблицы с настройками для расписаний
            page_tables = page.extract_tables({
                "vertical_strategy": "lines",
                "horizontal_strategy": "lines",
                "snap_tolerance": 3,
                "join_tolerance": 3,
                "edge_min_length": 10,
                "min_words_vertical": 2,
                "min_words_horizontal": 2,
            })
            
            if page_tables:
                tables.extend(page_tables)
    
    return tables


def clean_cell(cell):
    """Очищает текст ячейки."""
    if cell is None:
        return ""
    cell = str(cell).strip()
    # Убираем лишние пробелы и переносы
    cell = re.sub(r'\s+', ' ', cell)
    return cell


def convert_pdf_to_excel(pdf_path, output_path=None):
    """
    Конвертирует PDF файл расписания в Excel.
    """
    print(f"📄 Обработка: {os.path.basename(pdf_path)}")
    
    # Определяем имя выходного файла
    if output_path is None:
        base = os.path.splitext(pdf_path)[0]
        output_path = base + ".xlsx"
    
    # Извлекаем таблицы
    tables = extract_schedule_from_pdf(pdf_path)
    
    if not tables:
        print(f"   ⚠️ Таблицы не найдены в {pdf_path}")
        # Пробуем извлечь текст
        return extract_text_based(pdf_path, output_path)
    
    print(f"   ✅ Найдено таблиц: {len(tables)}")
    
    # Создаем Excel файл
    wb = Workbook()
    ws = wb.active
    ws.title = "Расписание"
    
    # Стили
    header_font = Font(bold=True, size=11)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font_white = Font(bold=True, size=11, color="FFFFFF")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    current_row = 1
    
    for table_idx, table in enumerate(tables):
        if not table:
            continue
        
        # Очищаем данные таблицы
        cleaned_table = []
        for row in table:
            cleaned_row = [clean_cell(cell) for cell in row]
            if any(cleaned_row):  # Пропускаем пустые строки
                cleaned_table.append(cleaned_row)
        
        if not cleaned_table:
            continue
        
        # Определяем максимальное количество колонок
        max_cols = max(len(row) for row in cleaned_table)
        
        # Записываем таблицу
        for row_idx, row in enumerate(cleaned_table):
            # Дополняем строку пустыми ячейками
            row = row + [""] * (max_cols - len(row))
            
            for col_idx, cell in enumerate(row):
                cell_obj = ws.cell(row=current_row, column=col_idx + 1, value=cell)
                cell_obj.border = border
                cell_obj.alignment = Alignment(wrap_text=True, vertical='top')
                
                # Заголовок таблицы
                if row_idx == 0:
                    cell_obj.font = header_font_white
                    cell_obj.fill = header_fill
                    cell_obj.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            
            current_row += 1
        
        # Пустая строка между таблицами
        current_row += 1
    
    # Автоширина колонок
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Сохраняем
    wb.save(output_path)
    print(f"   💾 Сохранено: {os.path.basename(output_path)}")
    
    return output_path


def extract_text_based(pdf_path, output_path):
    """
    Альтернативный метод: извлекает текст и пытается создать структурированный Excel.
    """
    print(f"   🔄 Пробуем текстовое извлечение...")
    
    with pdfplumber.open(pdf_path) as pdf:
        all_text = []
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                all_text.append(text)
    
    full_text = "\n".join(all_text)
    lines = [line.strip() for line in full_text.split('\n') if line.strip()]
    
    # Создаем простую таблицу из строк
    wb = Workbook()
    ws = wb.active
    ws.title = "Расписание"
    
    for row_idx, line in enumerate(lines, 1):
        ws.cell(row=row_idx, column=1, value=line)
    
    wb.save(output_path)
    print(f"   💾 Сохранено (текстовый режим): {os.path.basename(output_path)}")
    
    return output_path


def main():
    print("=" * 50)
    print("📊 Конвертация PDF в Excel")
    print("=" * 50)
    
    converted = []
    
    for filename in os.listdir(SCHEDULES_DIR):
        if not filename.lower().endswith('.pdf'):
            continue
        
        pdf_path = os.path.join(SCHEDULES_DIR, filename)
        try:
            output = convert_pdf_to_excel(pdf_path)
            converted.append(output)
        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
    
    print()
    print("=" * 50)
    if converted:
        print(f"✅ Конвертировано файлов: {len(converted)}")
        for f in converted:
            print(f"   • {os.path.basename(f)}")
    else:
        print("⚠️ Не найдено PDF файлов для конвертации")
    print("=" * 50)


if __name__ == '__main__':
    main()
