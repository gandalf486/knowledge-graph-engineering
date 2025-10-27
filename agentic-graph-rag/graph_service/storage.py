import sqlite3
import os

DB_PATH = os.environ.get("GRAPH_DB_PATH", "graph.db")

def get_conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            label TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        conn.commit()

def save_node(name, label):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("INSERT INTO nodes (name, label) VALUES (?, ?)", (name, label))
        conn.commit()

def get_nodes():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT name, label FROM nodes")
        return c.fetchall()
