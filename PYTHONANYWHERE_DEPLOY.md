# Деплой на PythonAnywhere

## 1. Регистрация

1. Зарегистрируйся на [pythonanywhere.com](https://www.pythonanywhere.com)
2. Выбери бесплатный тариф ( beginners )

## 2. Консоль

1. Открой "Consoles" → "Bash"
2. Клонируй репозиторий:
```bash
git clone <твой-репозиторий>
cd schedule-bot
```

## 3. Создание виртуального окружения

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 4. Запуск бота

```bash
# Проверка
python bot.py

# Останови бота (Ctrl+C) и запусти через nohup:
nohup python bot.py > bot.log 2>&1 &
```

## 5. Автозапуск (Always-on задача)

На бесплатном тарифе нужно обходное решение:

1. Создай файл `keep_alive.py`:
```python
import time
while True:
    time.sleep(600)  # Каждые 10 минут
```

2. Запусти в отдельной консоли:
```bash
python keep_alive.py
```

## 6. Просмотр логов

```bash
tail -f bot.log
```

## 7. Обновление бота

```bash
# Найди процесс
ps aux | grep bot.py

# Убей процесс
kill <PID>

# Обнови код
git pull

# Перезапусти
nohup python bot.py > bot.log 2>&1 &
```

---

**Ограничения бесплатного тарифа**: 
- Бот будет работать только когда ты онлайн
- Внешние сетевые запросы только к whitelisted сайтам (Telegram API работает)
