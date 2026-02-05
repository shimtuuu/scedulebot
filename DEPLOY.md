# 🚀 Деплой бота

## Быстрый старт

### Рекомендуемый вариант: Render.com (бесплатно)

1. Залей код на GitHub
2. Зарегистрируйся на [render.com](https://render.com)
3. Создай новый Web Service из GitHub
4. Укажи:
   - Build: `pip install -r requirements.txt`
   - Start: `python bot.py`
5. Готово! Бот запущен.

Подробнее: [RENDER_DEPLOY.md](RENDER_DEPLOY.md)

---

## Варианты деплоя

| Хостинг | Цена | Надежность | Сложность | Рекомендация |
|---------|------|------------|-----------|--------------|
| **Render** | Бесплатно | Средняя (засыпает) | Легко | ⭐ Для теста |
| **Fly.io** | Бесплатно (~5$ после) | Высокая | Средне | ⭐⭐ Для старта |
| **PythonAnywhere** | Бесплатно | Низкая | Легко | ❌ Только для теста |
| **Railway** | ~5$/мес | Высокая | Легко | ⭐⭐ Хороший вариант |
| **VPS (Hetzner)** | ~4-5€/мес | Максимальная | Средне | ⭐⭐⭐ Для продакшена |

---

## Подготовленные файлы

- `requirements.txt` - зависимости Python
- `Dockerfile` - контейнеризация
- `.dockerignore` - исключения для Docker

---

## Детальные инструкции

- [Render.com](RENDER_DEPLOY.md) - Бесплатный хостинг
- [Fly.io](FLY_IO_DEPLOY.md) - Современный хостинг с бесплатным tier
- [Railway](RAILWAY_DEPLOY.md) - Простой деплой
- [PythonAnywhere](PYTHONANYWHERE_DEPLOY.md) - Для знакомых с Python
- [VPS](VPS_DEPLOY.md) - Полный контроль (рекомендуется для продакшена)

---

## Перед деплоем

1. **Убедись, что в `config.json` правильный токен бота**
2. **Добавь файлы в Git:**
   ```bash
   git add requirements.txt Dockerfile .dockerignore
   git commit -m "Add deploy files"
   git push
   ```

---

## Частые проблемы

### Бот не запускается
- Проверь токен в config.json
- Проверь логи на хостинге

### Данные теряются после перезапуска
- Нужно настроить persistent disk/volume
- Смотри инструкции для конкретного хостинга

### Ошибки зависимостей
- Убедись, что requirements.txt актуальный
- Проверь версию Python (нужна 3.11+)
