import sqlite3
import os
from storage import get_conn

def link_node_to_source(node_id, source_doc_id, version):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS node_sources (
            node_id INTEGER,
            source_doc_id INTEGER,
            version TEXT,
            PRIMARY KEY (node_id, source_doc_id, version)
        )
        """)
        c.execute("INSERT OR REPLACE INTO node_sources (node_id, source_doc_id, version) VALUES (?, ?, ?)", (node_id, source_doc_id, version))
        conn.commit()

def get_nodes_by_source(source_doc_id):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT node_id FROM node_sources WHERE source_doc_id = ?", (source_doc_id,))
        return [row[0] for row in c.fetchall()]

def delete_nodes_by_source(source_doc_id):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("DELETE FROM node_sources WHERE source_doc_id = ?", (source_doc_id,))
        conn.commit()
