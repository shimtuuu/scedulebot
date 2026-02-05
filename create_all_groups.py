#!/usr/bin/env python3
"""
Создает Excel файлы расписаний для всех групп из скриншотов.
"""

import os
import openpyxl
from copy import copy

SCHEDULES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schedules')
TEMPLATE_PATH = os.path.join(SCHEDULES_DIR, 'Ю 924_2 и 1125.xlsx')

# Все группы из скриншотов
ALL_GROUPS = [
    # 1125
    ("П 1125", "1"),
    ("Ю 1125", "1"),
    ("Т 1125", "1"),
    ("Л 1125", "1"),
    # 1124
    ("Л 1124", "1"),
    ("П 1124", "1"),
    ("Э 1124", "1"),
    # 1123
    ("П 1123", "1"),
    # 925
    ("Ю 925", "1"),
    ("Ю 925", "2"),
    ("Т 925", "1"),
    ("Т 925", "2"),
    ("Т 925", "3"),
    ("П 925", "1"),
    ("П 925", "2"),
    ("П 925", "3"),
    ("Л 925", "1"),
    ("Л 925", "2"),
    ("Э 925", "1"),
    # 924
    ("П 924", "1"),
    ("П 924", "2"),
    ("Ю 924", "1"),
    ("Ю 924", "2"),
    ("Т 924", "1"),
    ("Т 924", "2"),
    ("Т 924", "3"),
    ("Т 924", "4"),
    ("Л 924", "1"),
    ("Э 924", "1"),
    # 923
    ("Л 923", "1"),
    ("К 923", "1"),
    ("Ю 923", "1"),
    ("Ю 923", "2"),
    ("Э 923", "1"),
    ("Э 923", "2"),
    ("П 923", "1"),
    ("П 923", "2"),
    ("П 923", "3"),
    ("К 923", "2"),
    # 922
    ("П 922", "1"),
    ("П 922", "2"),
    ("П 922", "3"),
]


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


def create_schedule_template(output_path, group_name):
    """Создает пустой шаблон расписания для группы."""
    template_wb = openpyxl.load_workbook(TEMPLATE_PATH)
    template_ws = template_wb.active
    
    wb = openpyxl.Workbook()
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
    
    # Копируем ячейки
    for row in template_ws.iter_rows():
        for cell in row:
            if isinstance(cell, openpyxl.cell.cell.MergedCell):
                continue
            new_cell = ws.cell(row=cell.row, column=cell.column)
            new_cell.value = cell.value
            copy_cell_style(cell, new_cell)
    
    # Обновляем заголовок с группой
    ws['A5'] = f'Группа - о-{group_name}'
    ws['A7'] = '__.__.2026'
    
    wb.save(output_path)


def main():
    print("=" * 60)
    print("📊 Создание шаблонов расписаний для всех групп")
    print("=" * 60)
    
    if not os.path.exists(TEMPLATE_PATH):
        print(f"❌ Шаблон не найден: {TEMPLATE_PATH}")
        return
    
    os.makedirs(SCHEDULES_DIR, exist_ok=True)
    
    created = []
    
    for letter, num in ALL_GROUPS:
        group_name = f"{letter} {num}"
        file_name = f"{letter} {num}.xlsx"
        output_path = os.path.join(SCHEDULES_DIR, file_name)
        
        # Пропускаем если файл уже существует (не перезаписываем)
        if os.path.exists(output_path):
            print(f"  ⏭️  {file_name} (уже существует)")
            continue
        
        try:
            create_schedule_template(output_path, group_name)
            created.append(file_name)
            print(f"  ✅ {file_name}")
        except Exception as e:
            print(f"  ❌ {file_name}: {e}")
    
    print()
    print("=" * 60)
    print(f"✅ Создано файлов: {len(created)}")
    print(f"📁 Всего групп: {len(ALL_GROUPS)}")
    print("=" * 60)


if __name__ == '__main__':
    main()
