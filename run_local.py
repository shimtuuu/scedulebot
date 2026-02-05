#!/usr/bin/env python3
"""
Локальный сервер для Mini App (без внешних зависимостей).
Использует встроенный http.server.

Запуск: python3 run_local.py
"""

import os
import sys
import json
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

# Добавляем путь к app
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.groups import refresh_groups, export_groups_json
from app.settings import DEFAULT_SCHEDULES_DIR

# Порт сервера
PORT = 8081
WEBAPP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'webapp')


class CORSRequestHandler(SimpleHTTPRequestHandler):
    """HTTP Handler с поддержкой CORS для Telegram WebApp."""
    
    def __init__(self, *args, **kwargs):
        # Устанавливаем директорию для serve
        super().__init__(*args, directory=WEBAPP_DIR, **kwargs)
    
    def end_headers(self):
        # Добавляем CORS заголовки
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        super().end_headers()
    
    def do_OPTIONS(self):
        # Обрабатываем preflight запросы
        self.send_response(200)
        self.end_headers()
    
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        # API endpoint для групп
        if path == '/api/groups':
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.end_headers()
            
            json_path = os.path.join(WEBAPP_DIR, 'groups.json')
            if os.path.exists(json_path):
                with open(json_path, 'r', encoding='utf-8') as f:
                    data = f.read()
                self.wfile.write(data.encode('utf-8'))
            else:
                self.wfile.write(b'[]')
            return
        
        # Для корневого пути отдаем index.html
        if path == '/':
            self.path = '/index.html'
        
        # Стандартная обработка
        super().do_GET()
    
    def log_message(self, format, *args):
        # Красивый вывод логов
        print(f"[{self.log_date_time_string()}] {args[0]}")


def ensure_groups_json():
    """Генерирует groups.json если нужно."""
    json_path = os.path.join(WEBAPP_DIR, 'groups.json')
    
    if not os.path.exists(json_path) or os.path.getsize(json_path) == 0:
        print("🔄 Генерация groups.json...")
        refresh_groups(DEFAULT_SCHEDULES_DIR)
        count = export_groups_json(json_path)
        print(f"✅ Сгенерировано {count} групп")
    else:
        print(f"✅ groups.json уже существует")
    
    return json_path


def main():
    print("=" * 50)
    print("🚀 Telegram Mini App - Локальный сервер")
    print("=" * 50)
    
    # Проверяем/генерируем groups.json
    ensure_groups_json()
    
    print()
    print(f"📁 Папка webapp: {WEBAPP_DIR}")
    print()
    
    # Запускаем сервер
    server = HTTPServer(('0.0.0.0', PORT), CORSRequestHandler)
    
    print(f"🌐 Сервер запущен:")
    print(f"   Локально:    http://localhost:{PORT}")
    print(f"   В сети:      http://0.0.0.0:{PORT}")
    print()
    print("📱 Mini App URL для config.json:")
    print(f"   http://localhost:{PORT}/index.html")
    print()
    print("⚠️  Для работы в Telegram нужен HTTPS!")
    print("   Используйте ngrok: ngrok http 8080")
    print()
    print("Для остановки нажмите Ctrl+C")
    print("=" * 50)
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n🛑 Сервер остановлен")
        server.shutdown()


if __name__ == '__main__':
    main()
