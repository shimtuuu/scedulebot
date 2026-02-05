import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
DB_PATH = os.path.join(BASE_DIR, "data.sqlite3")
DEFAULT_SCHEDULES_DIR = os.path.join(BASE_DIR, "schedules")

CACHE_DIR = os.path.join(BASE_DIR, "changes_cache")
CACHE_INDEX = os.path.join(CACHE_DIR, "index.jsonl")

HISTORY_SCANNER_PATH = os.path.join(BASE_DIR, "history_scanner.py")

DB_PATH = "data.sqlite3"
DEFAULT_SCHEDULES_DIR = "schedules"

CACHE_DIR = "changes_cache"
CACHE_INDEX = os.path.join(CACHE_DIR, "index.jsonl")

HISTORY_SCANNER_PATH = "history_scanner.py"

BTN_TODAY = "📅 Сегодня"
BTN_TOMORROW = "📆 Завтра"
BTN_WEEK = "📚 Вся неделя"
BTN_CHANGE_GROUP = "🏷 Сменить группу"
BTN_LIST_GROUPS = "📋 Список групп"

RUS_DAYS = {
    0: "Понедельник",
    1: "Вторник",
    2: "Среда",
    3: "Четверг",
    4: "Пятница",
    5: "Суббота",
    6: "Воскресенье"
}
DAY_NAMES = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота"]

MONTHS_RU = {
    "января": 1, "февраля": 2, "марта": 3, "апреля": 4,
    "мая": 5, "июня": 6, "июля": 7, "августа": 8,
    "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12
}
