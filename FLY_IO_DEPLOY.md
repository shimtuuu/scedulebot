# Деплой на Fly.io

## 1. Установка CLI

```bash
# macOS/Linux
curl -L https://fly.io/install.sh | sh

# Или через brew
brew install flyctl
```

## 2. Логин

```bash
fly auth login
```

## 3. Инициализация проекта

```bash
cd project
fly launch
```

Ответь на вопросы:
- **App Name**: `schedule-bot` (или сгенерирует)
- **Region**: выбери ближайший (например, `ams` или `waw`)
- **PostgreSQL**: No
- **Redis**: No
- **Deploy now**: No (сначала настроим)

## 4. Создание Volume (для данных)

```bash
fly volumes create bot_data --size 1 --region <region>
```

## 5. Настройка fly.toml

```toml
app = 'schedule-bot'
primary_region = 'waw'

[build]
  dockerfile = "Dockerfile"

[[mounts]]
  source = 'bot_data'
  destination = '/app/data'

[http_service]
  internal_port = 8080
  force_https = true
  auto_stop_machines = 'off'
  auto_start_machines = true
  min_machines_running = 1
  processes = ['app']

[[vm]]
  size = 'shared-cpu-1x'
  memory = '256mb'
```

## 6. Деплой

```bash
fly deploy
```

## 7. Просмотр логов

```bash
fly logs
```

## 8. Перезапуск

```bash
fly restart
```
