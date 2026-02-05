# Деплой на VPS

## Специальная инструкция для Python 3.6 (AlmaLinux 8 / CentOS 8 / RHEL 8)

Если на вашем сервере **Python 3.6.8** (стандарт для AlmaLinux 8 / CentOS 8):

### 1. Установка Python 3.6 и зависимостей

```bash
# AlmaLinux / CentOS 8
sudo dnf install -y python36 python36-pip git

# Или через yum (старая версия)
sudo yum install -y python36 python36-pip git
```

### 2. Создание виртуального окружения

```bash
cd /путь/к/проекту
python3.6 -m venv venv
source venv/bin/activate
```

### 3. Установка зависимостей для Python 3.6

⚠️ **Важно:** Используйте специальный requirements файл:

```bash
pip install -r requirements-py36.txt
```

### 4. Запуск бота (Python 3.6 версия)

```bash
python bot_py36.py
```

### 5. Systemd сервис для Python 3.6

```bash
sudo nano /etc/systemd/system/schedule-bot.service
```

```ini
[Unit]
Description=Schedule Telegram Bot (Python 3.6)
After=network.target

[Service]
Type=simple
User=botuser
WorkingDirectory=/home/botuser/schedule-bot
Environment=PYTHONUNBUFFERED=1
ExecStart=/home/botuser/schedule-bot/venv/bin/python /home/botuser/schedule-bot/bot_py36.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable schedule-bot
sudo systemctl start schedule-bot
```

---

## Стандартный деплой (Ubuntu/Debian с Python 3.9+)

## 1. Покупка VPS

Рекомендуемые провайдеры:
- **Hetzner**: ~4-5€/мес (отличное соотношение цена/качество)
- **DigitalOcean**: ~6$/мес
- **Vultr**: ~5$/мес
- **Timeweb Cloud**: ~300₽/мес (Россия)

Выбери сервер с:
- Ubuntu 22.04 LTS
- 1 CPU, 1-2 GB RAM
- 10-20 GB SSD

## 2. Подключение к серверу

```bash
ssh root@<IP_СЕРВЕРА>
```

## 3. Обновление системы

```bash
apt update && apt upgrade -y
```

## 4. Установка Python и зависимостей

```bash
apt install -y python3 python3-pip python3-venv git
```

## 5. Создание пользователя (опционально, но рекомендуется)

```bash
adduser botuser
usermod -aG sudo botuser
su - botuser
```

## 6. Клонирование проекта

```bash
cd ~
git clone <твой-репозиторий>
cd schedule-bot
```

## 7. Настройка окружения

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 8. Тестовый запуск

```bash
python bot.py
```

Останови (Ctrl+C) после проверки.

## 9. Создание systemd сервиса

```bash
sudo nano /etc/systemd/system/schedule-bot.service
```

Содержимое:
```ini
[Unit]
Description=Schedule Telegram Bot
After=network.target

[Service]
Type=simple
User=botuser
WorkingDirectory=/home/botuser/schedule-bot
Environment=PYTHONUNBUFFERED=1
ExecStart=/home/botuser/schedule-bot/venv/bin/python /home/botuser/schedule-bot/bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

## 10. Запуск сервиса

```bash
sudo systemctl daemon-reload
sudo systemctl enable schedule-bot
sudo systemctl start schedule-bot
```

## 11. Проверка статуса

```bash
sudo systemctl status schedule-bot
sudo journalctl -u schedule-bot -f  # Логи в реальном времени
```

## 12. Управление

```bash
# Перезапуск
sudo systemctl restart schedule-bot

# Остановка
sudo systemctl stop schedule-bot

# Обновление после git pull
sudo systemctl restart schedule-bot
```

## 13. Автоматическое обновление (опционально)

Создай скрипт `/home/botuser/update_bot.sh`:
```bash
#!/bin/bash
cd /home/botuser/schedule-bot
git pull
sudo systemctl restart schedule-bot
```

```bash
chmod +x /home/botuser/update_bot.sh
```

Добавь в crontab для автообновления каждый час:
```bash
crontab -e
# Добавь строку:
0 * * * * /home/botuser/update_bot.sh >> /home/botuser/update.log 2>&1
```
