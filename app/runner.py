import os
import time
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)
from telegram.request import HTTPXRequest

from .logging_setup import setup_logging
from .config_loader import get_runtime_config
from .cache import cache_init
from .db import db_init
from .groups import refresh_groups

from .handlers_admin import check_for_all, bind_topic, backfill, diag_cache
from .handlers_private import handle_private_text, start, show_menu, handle_callback
from .handlers_changes import handle_changes, handle_schedule_file
from .miniapp import miniapp_entry

log = setup_logging()


def build_app(cfg: dict):
    request = HTTPXRequest(
        connect_timeout=10,
        read_timeout=30,
        write_timeout=30,
    )

    app = (
        ApplicationBuilder()
        .token(cfg["BOT_TOKEN"])
        .request(request)
        .build()
    )

    # пробрасываем конфиг внутрь handlers
    app.bot_data["ADMINS"] = cfg["ADMINS"]
    app.bot_data["SCHEDULES_DIR"] = cfg["SCHEDULES_DIR"]
    app.bot_data["WEBAPP_URL"] = cfg.get("WEBAPP_URL", "")

    # команды
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", show_menu))
    app.add_handler(CommandHandler("webapp", miniapp_entry))
    app.add_handler(CommandHandler("checkforall", check_for_all))
    app.add_handler(CommandHandler("bindtopic", bind_topic))
    app.add_handler(CommandHandler("backfill", backfill))
    app.add_handler(CommandHandler("diagcache", diag_cache))

    log.info("WEBAPP_URL configured: %s", cfg.get("WEBAPP_URL", "NOT SET"))

    # личка - WebApp данные (высокий приоритет)
    from .handlers_private import handle_webapp_data
    app.add_handler(
        MessageHandler(filters.ChatType.PRIVATE, handle_webapp_data),
        group=0
    )
    
    # личка - текстовые сообщения
    app.add_handler(
        MessageHandler(filters.ChatType.PRIVATE & filters.TEXT, handle_private_text),
        group=1
    )
    
    # личка - callback (inline кнопки)
    app.add_handler(
        CallbackQueryHandler(handle_callback)
    )

    # группы / каналы - текст (изменения)
    app.add_handler(
        MessageHandler(~filters.ChatType.PRIVATE & filters.TEXT, handle_changes)
    )
    
    # группы / каналы - документы (файлы расписаний)
    app.add_handler(
        MessageHandler(~filters.ChatType.PRIVATE & filters.Document.ALL, handle_schedule_file)
    )

    return app


def main():
    cfg = get_runtime_config()

    os.makedirs(cfg["SCHEDULES_DIR"], exist_ok=True)
    cache_init()
    db_init()
    refresh_groups(cfg["SCHEDULES_DIR"])

    log.info("BOT STARTED")

    while True:
        try:
            app = build_app(cfg)
            app.run_polling(drop_pending_updates=True)
        except KeyboardInterrupt:
            log.warning("Bot stopped manually")
            break
        except Exception as e:
            log.error("CRASH: %s", e)
            time.sleep(3)
