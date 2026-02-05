import datetime as dt
import sqlite3
from typing import Optional

from .settings import DB_PATH

def _column_exists(cur: sqlite3.Cursor, table: str, col: str) -> bool:
    cur.execute(f"PRAGMA table_info({table})")
    cols = [row[1] for row in cur.fetchall()]
    return col in cols

def db_init(log=None):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS channel_changes(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_key TEXT NOT NULL,
            date_iso TEXT NOT NULL,
            raw_text TEXT NOT NULL,
            cleaned_text TEXT NOT NULL,
            message_id INTEGER,
            created_at TEXT NOT NULL
        );
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_changes ON channel_changes(group_key, date_iso);")

    if not _column_exists(cur, "channel_changes", "chat_id"):
        cur.execute("ALTER TABLE channel_changes ADD COLUMN chat_id INTEGER;")
        if log: log.info("DB MIGRATION: added channel_changes.chat_id")
    if not _column_exists(cur, "channel_changes", "thread_id"):
        cur.execute("ALTER TABLE channel_changes ADD COLUMN thread_id INTEGER;")
        if log: log.info("DB MIGRATION: added channel_changes.thread_id")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS topic_bindings(
            chat_id INTEGER NOT NULL,
            thread_id INTEGER NOT NULL,
            group_key TEXT NOT NULL,
            bound_by INTEGER,
            bound_at TEXT NOT NULL,
            PRIMARY KEY (chat_id, thread_id)
        );
    """)

    con.commit()
    con.close()

def db_save_change(group_key: str, date_iso: str, raw_text: str, cleaned_text: str,
                   message_id: Optional[int], chat_id: Optional[int], thread_id: Optional[int]):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        INSERT INTO channel_changes(group_key, date_iso, raw_text, cleaned_text, message_id, chat_id, thread_id, created_at)
        VALUES(?,?,?,?,?,?,?,?)
    """, (
        group_key, date_iso, raw_text, cleaned_text, message_id,
        chat_id, thread_id, dt.datetime.now().isoformat(timespec="seconds")
    ))
    con.commit()
    con.close()

def db_get_change(group_key: str, date_iso: str, log=None) -> Optional[str]:
    try:
        con = sqlite3.connect(DB_PATH)
        cur = con.cursor()
        cur.execute("""
            SELECT cleaned_text
            FROM channel_changes
            WHERE group_key = ? AND date_iso = ?
            ORDER BY id DESC
            LIMIT 1
        """, (group_key, date_iso))
        row = cur.fetchone()
        con.close()
        return row[0] if row else None
    except Exception as e:
        if log: log.error("DB read failed: %s", e)
        return None

def db_set_topic_binding(chat_id: int, thread_id: int, group_key: str, bound_by: Optional[int]):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        INSERT INTO topic_bindings(chat_id, thread_id, group_key, bound_by, bound_at)
        VALUES(?,?,?,?,?)
        ON CONFLICT(chat_id, thread_id) DO UPDATE SET
            group_key=excluded.group_key,
            bound_by=excluded.bound_by,
            bound_at=excluded.bound_at
    """, (chat_id, thread_id, group_key, bound_by, dt.datetime.now().isoformat(timespec="seconds")))
    con.commit()
    con.close()

def db_get_topic_binding(chat_id: int, thread_id: int) -> Optional[str]:
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        SELECT group_key
        FROM topic_bindings
        WHERE chat_id = ? AND thread_id = ?
        LIMIT 1
    """, (chat_id, thread_id))
    row = cur.fetchone()
    con.close()
    return row[0] if row else None
