import sqlite3
import os
import logging
import hashlib
DB_PATH = os.environ.get("ENTITY_DB_PATH", "entity_extraction.db")

def get_conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT,
            label TEXT,
            block INTEGER,
            chunk_text TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS outbox (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT,
            payload TEXT,
            event_idempotency_key TEXT,
            event_status TEXT DEFAULT 'pending'
        )''')
        c.execute('''CREATE UNIQUE INDEX IF NOT EXISTS idx_outbox_idempotency ON outbox(event_idempotency_key)''')
        conn.commit()

def save_entity_with_outbox(chunk_text, text, label, block, outbox_event):
    with get_conn() as conn:
        c = conn.cursor()
        # Compute idempotency key (e.g., hash of event_type+payload)
        idempotency_key = hashlib.sha256((outbox_event["event_type"] + outbox_event["payload"]).encode()).hexdigest()
        try:
            c.execute("INSERT INTO entities (text, label, block, chunk_text) VALUES (?, ?, ?, ?)",
                      (text, label, block, chunk_text))
            c.execute("INSERT OR IGNORE INTO outbox (event_type, payload, event_idempotency_key, event_status) VALUES (?, ?, ?, ?)",
                      (outbox_event["event_type"], outbox_event["payload"], idempotency_key, 'pending'))
            conn.commit()
        except Exception as e:
            logging.error(f"Idempotent outbox insert failed: {e}")
            conn.rollback()

def get_pending_outbox_events():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT id, event_type, payload FROM outbox WHERE event_status = 'pending'")
        return c.fetchall()

def mark_outbox_event_sent(event_id):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("UPDATE outbox SET event_status = 'sent' WHERE id = ?", (event_id,))
        conn.commit()

def get_entities():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT chunk_text, entity_text, entity_label, block FROM entities")
        return c.fetchall()
