import json
import os
from typing import Any, Dict, Set, Optional

from dotenv import load_dotenv

from .settings import CONFIG_PATH, DEFAULT_SCHEDULES_DIR

# Загружаем переменные окружения из .env файла
load_dotenv()


def load_config() -> Dict[str, Any]:
    if not os.path.exists(CONFIG_PATH):
        raise FileNotFoundError(f"Нет {CONFIG_PATH} рядом с bot.py")
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_runtime_config() -> Dict[str, Any]:
    cfg = load_config()

    # Приоритет: переменные окружения > config.json
    bot_token = os.getenv("BOT_TOKEN") or cfg.get("bot_token")
    if not bot_token:
        raise ValueError("Не найден BOT_TOKEN (ни в .env, ни в config.json)")

    schedules_dir = os.getenv("SCHEDULES_DIR") or cfg.get("schedules_dir", DEFAULT_SCHEDULES_DIR)
    
    # Парсим ADMINS из env или берем из config
    admins_env = os.getenv("ADMINS")
    if admins_env:
        admins = set(int(x.strip()) for x in admins_env.split(",") if x.strip())
    else:
        admins = set(cfg.get("admins", []))
    
    webapp_url = os.getenv("WEBAPP_URL") or cfg.get("WEBAPP_URL", "")

    return {
        "CFG": cfg,
        "BOT_TOKEN": bot_token,
        "SCHEDULES_DIR": schedules_dir,
        "ADMINS": admins,
        "WEBAPP_URL": webapp_url,
    }


def is_admin(user_id: Optional[int], admins: Set[int]) -> bool:
    if user_id is None:
        return False
    if not admins:
        return True
    return user_id in admins
