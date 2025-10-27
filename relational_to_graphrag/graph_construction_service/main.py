import json
import logging
from fastapi import FastAPI
from common.outbox import init_db, get_pending_events, mark_event_sent
from common.graphdb import Neo4jAdapter
from common.config import settings

app = FastAPI()
init_db()

neo = Neo4jAdapter(settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD)
try:
    neo.connect()
except Exception:
    logging.warning("Neo4j connection failed; ensure DB is up")

@app.get('/health')
def health():
    return {"status": "ok"}

def process_outbox():
    events = get_pending_events()
    for event_id, event_type, payload in events:
        payload = json.loads(payload)
        if event_type == 'ontology_approved':
            # Build nodes/edges in Neo4j based on ontology or forward to enrichment
            ontology = payload.get('ontology')
            # stub: no-op for now
            mark_event_sent(event_id)

@app.post('/run')
def run_once():
    process_outbox()
    return {"status": "ok"}
