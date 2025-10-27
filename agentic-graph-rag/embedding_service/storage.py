import sqlite3
import os

DB_PATH = os.environ.get("EMBEDDING_DB_PATH", "embedding.db")

def get_conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS embeddings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT,
            embedding TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        conn.commit()

def save_embedding(text, embedding):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("INSERT INTO embeddings (text, embedding) VALUES (?, ?)", (text, embedding))
        conn.commit()

def get_embeddings():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT text, embedding FROM embeddings")
        return c.fetchall()
