# Деплой на Railway.app

## 1. Подготовка

1. Зарегистрируйся на [railway.app](https://railway.app)
2. Установи CLI (опционально): `npm i -g @railway/cli`

## 2. Деплой через Dashboard

1. Нажми "New Project" → "Deploy from GitHub repo"
2. Выбери репозиторий
3. Railway автоматически определит Python проект
4. Добавь переменные окружения в разделе "Variables"

## 3. Деплой через CLI

```bash
# Установи CLI
npm i -g @railway/cli

# Логин
railway login

# Привяжи проект
railway link

# Деплой
railway up
```

## 4. Постоянное хранилище (Volume)

1. В проекте перейди в раздел "Volumes"
2. Создай volume с mount path `/app/data`

## 5. Настройка

Создай файл `railway.json`:
```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "NIXPACKS"
  },
  "deploy": {
    "startCommand": "python bot.py",
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```
