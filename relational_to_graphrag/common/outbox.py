import sqlite3
import json
from typing import List, Dict, Any
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "metadata.db"

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS outbox (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_type TEXT,
        payload TEXT,
        idempotency_key TEXT UNIQUE,
        status TEXT DEFAULT 'pending'
    )''')
    conn.commit()
    conn.close()

def enqueue_event(event_type: str, payload: Dict[str, Any], idempotency_key: str = None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    payload_str = json.dumps(payload)
    try:
        c.execute('''INSERT OR IGNORE INTO outbox (event_type, payload, idempotency_key) VALUES (?, ?, ?)''',
                  (event_type, payload_str, idempotency_key))
        conn.commit()
    finally:
        conn.close()

def get_pending_events(limit: int = 100):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, event_type, payload FROM outbox WHERE status = 'pending' LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

def mark_event_sent(event_id: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE outbox SET status = 'sent' WHERE id = ?", (event_id,))
    conn.commit()
    conn.close()
