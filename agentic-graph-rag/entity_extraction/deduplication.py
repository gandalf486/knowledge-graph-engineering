def is_duplicate_event(event_idempotency_key, db_conn):
    c = db_conn.cursor()
    c.execute("SELECT 1 FROM outbox WHERE event_idempotency_key = ? AND event_status = 'sent'", (event_idempotency_key,))
    return c.fetchone() is not None

def mark_duplicate_event(event_idempotency_key, db_conn):
    c = db_conn.cursor()
    c.execute("UPDATE outbox SET event_status = 'duplicate' WHERE event_idempotency_key = ?", (event_idempotency_key,))
    db_conn.commit()
import sqlite3
import os
from difflib import SequenceMatcher
from storage import get_conn

def get_entities_by_block(block):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT id, entity_text FROM entities WHERE block = ?", (block,))
        return c.fetchall()

def deduplicate_block(block, threshold=0.9):
    entities = get_entities_by_block(block)
    n = len(entities)
    duplicates = set()
    for i in range(n):
        for j in range(i+1, n):
            sim = SequenceMatcher(None, entities[i][1], entities[j][1]).ratio()
            if sim >= threshold:
                duplicates.add((entities[i][0], entities[j][0]))
    return list(duplicates)

def deduplicate_all_blocks():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT DISTINCT block FROM entities")
        blocks = [row[0] for row in c.fetchall()]
    all_dupes = {}
    for block in blocks:
        all_dupes[block] = deduplicate_block(block)
    return all_dupes
