# Быстрый деплой без GitHub

## Вариант 1: Через SCP (Mac/Linux)

### 1. Подготовь сервер
Купи VPS (Hetzner, Timeweb, DigitalOcean) и подключись:
```bash
ssh root@IP_СЕРВЕРА
```

### 2. Установи Python на сервере
```bash
apt update && apt install -y python3 python3-venv python3-pip
```

### 3. Скопируй файлы (на своём компьютере)
```bash
cd ~/Downloads/shimtu/project

# Скопируй всю папку на сервер
scp -r . root@IP_СЕРВЕРА:/opt/schedule-bot
```

### 4. Запусти бота на сервере
```bash
ssh root@IP_СЕРВЕРА
cd /opt/schedule-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python bot.py
```

---

## Вариант 2: Через архив (если нет scp)

### 1. Создай архив
```bash
cd ~/Downloads/shimtu/project
zip -r bot.zip . -x "venv/*" "__pycache__/*" "*.pyc"
```

### 2. Загрузи на сервер через SFTP
Используй FileZilla, Cyberduck или любой SFTP клиент:
- Хост: IP твоего сервера
- Логин: root
- Пароль: пароль от сервера
- Порт: 22

Загрузи `bot.zip` в папку `/opt/`

### 3. Разверни на сервере
```bash
ssh root@IP_СЕРВЕРА
apt update && apt install -y python3 python3-venv python3-pip unzip
cd /opt
mkdir schedule-bot && cd schedule-bot
unzip ../bot.zip

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python bot.py
```

---

## Вариант 3: Автоматический скрипт деплоя

### На сервере выполни одной командой:
```bash
curl -fsSL https://pastebin.com/raw/XXXXX | bash
```

Или создай файл `install.sh` локально и запусти на сервере:

```bash
#!/bin/bash
# install.sh

APP_DIR="/opt/schedule-bot"

echo "=== Установка бота ==="

# Обновление системы
apt update && apt install -y python3 python3-venv python3-pip git

# Создание папки
mkdir -p $APP_DIR
cd $APP_DIR

# Создание окружения
python3 -m venv venv
source venv/bin/activate

# Здесь нужно вручную загрузить файлы!
echo "Загрузи файлы проекта в $APP_DIR и нажми Enter"
read

# Установка зависимостей
pip install -r requirements.txt

# Создание systemd сервиса
cat > /etc/systemd/system/schedule-bot.service << 'EOF'
[Unit]
Description=Schedule Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/schedule-bot
ExecStart=/opt/schedule-bot/venv/bin/python bot.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable schedule-bot
systemctl start schedule-bot

echo "=== Бот установлен! ==="
echo "Статус: systemctl status schedule-bot"
echo "Логи: journalctl -u schedule-bot -f"
```

Запуск:
```bash
chmod +x install.sh
./install.sh
```

---

## Проверка после деплоя

```bash
# Проверь статус
systemctl status schedule-bot

# Смотри логи
journalctl -u schedule-bot -f

# Перезапусти если нужно
systemctl restart schedule-bot
```

---

## Обновление бота (без GitHub)

```bash
# На сервере
systemctl stop schedule-bot

# С компьютера перекинь новые файлы
scp -r . root@IP_СЕРВЕРА:/opt/schedule-bot

# На сервере запусти
systemctl start schedule-bot
```
