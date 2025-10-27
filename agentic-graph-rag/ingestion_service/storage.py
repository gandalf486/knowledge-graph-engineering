import sqlite3
import os

DB_PATH = os.environ.get("INGESTION_DB_PATH", "ingestion.db")

def get_conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT,
            filepath TEXT,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        c.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id INTEGER,
            chunk_index INTEGER,
            text TEXT,
            FOREIGN KEY(file_id) REFERENCES files(id)
        )
        """)
        conn.commit()

def save_file(filename, filepath):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("INSERT INTO files (filename, filepath) VALUES (?, ?)", (filename, filepath))
        conn.commit()
        return c.lastrowid

def save_chunk(file_id, chunk_index, text):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("INSERT INTO chunks (file_id, chunk_index, text) VALUES (?, ?, ?)", (file_id, chunk_index, text))
        conn.commit()

def get_chunks(file_id):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT chunk_index, text FROM chunks WHERE file_id = ? ORDER BY chunk_index", (file_id,))
        return c.fetchall()
