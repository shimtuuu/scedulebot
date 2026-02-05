# Деплой на Render.com

## 1. Подготовка

1. Зарегистрируйся на [render.com](https://render.com)
2. Подключи GitHub репозиторий

## 2. Создание Web Service

1. На Render нажми "New +" → "Web Service"
2. Выбери репозиторий с проектом
3. Настройки:
   - **Name**: `schedule-bot` (или любое другое)
   - **Environment**: `Python`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python bot.py`
4. Нажми "Create Web Service"

## 3. Environment Variables (если нужно)

В разделе "Environment" добавь переменные, если хочешь перезаписать конфиг:
- `BOT_TOKEN` - токен бота
- `ADMIN_ID` - ID админа
- `WEBAPP_URL` - URL веб-приложения

## 4. Disk (для сохранения данных)

Чтобы данные не терялись при перезапуске:
1. В разделе "Disks" создай диск:
   - **Name**: `bot-data`
   - **Mount Path**: `/app/data`
   - **Size**: 1 GB

## 5. Обновление кода

При каждом push в main ветку Render автоматически перезапустит сервис.

---

**Примечание**: На бесплатном тарифе Render "засыпает" после 15 минут неактивности. Для бота это не проблема, т.к. polling поддерживает соединение.
