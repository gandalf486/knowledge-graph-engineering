import requests
import json
import logging

def trigger_graph_migration(new_schema, old_schema=None):
    """
    Simulate a migration job: diff new and old schema, and call the graph service to update affected nodes/edges.
    """
    # For now, just log the migration event and call a dummy endpoint
    try:
        payload = {
            "new_schema": new_schema,
            "old_schema": old_schema
        }
        # Replace with actual graph service migration endpoint
        resp = requests.post("http://localhost:8004/migrate_schema", json=payload)
        logging.info(f"Migration triggered: {resp.status_code} {resp.text}")
        return resp.json()
    except Exception as e:
        logging.error(f"Migration failed: {e}")
        return {"error": str(e)}
