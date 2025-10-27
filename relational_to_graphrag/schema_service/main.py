
from .review_queue import router as review_queue_router
from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
import json
import logging
from common.config import settings
from common.outbox import init_db, enqueue_event
import sqlalchemy
from sqlalchemy import create_engine, inspect
from common.rate_limiter import TokenBucket
import openai
import redis
from typing import Dict, Any, List
from datetime import datetime
import uuid

app = FastAPI()
app.include_router(review_queue_router)
init_db()

cache = redis.Redis.from_url(settings.REDIS_URL)

class OntologyProposal(BaseModel):
    ontology: dict
    source_schema: dict
    confidence: float
    flagged_for_review: bool = False
    explanation: str = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/inspect_schema")
def inspect_schema():
    engine = create_engine(settings.DATABASE_URL)
    inspector = inspect(engine)
    schema = {}
    for table_name in inspector.get_table_names():
        columns = inspector.get_columns(table_name)
        fks = inspector.get_foreign_keys(table_name)
        schema[table_name] = {"columns": columns, "fks": fks}
    return schema


def compute_embedding(text: str) -> List[float]:
    # Use OpenAI or fallback stub
    try:
        if settings.OPENAI_API_KEY:
            resp = openai.Embedding.create(input=[text], model="text-embedding-ada-002", api_key=settings.OPENAI_API_KEY)
            return resp['data'][0]['embedding']
    except Exception as e:
        logging.warning(f"Embedding failed: {e}")
    return [0.0] * 768

def cosine_similarity(a: List[float], b: List[float]) -> float:
    import numpy as np
    a, b = np.array(a), np.array(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))

def group_similar_entities(schema: Dict[str, Any], threshold: float = 0.85) -> Dict[str, List[str]]:
    # Group tables/columns by embedding similarity
    groups = {}
    embeddings = {}
    for table in schema:
        emb = compute_embedding(table)
        embeddings[table] = emb
    used = set()
    for t1 in schema:
        if t1 in used:
            continue
        group = [t1]
        for t2 in schema:
            if t1 != t2 and t2 not in used:
                sim = cosine_similarity(embeddings[t1], embeddings[t2])
                if sim > threshold:
                    group.append(t2)
                    used.add(t2)
        used.add(t1)
        groups[t1] = group
    return groups

def call_llm_for_ontology(schema: dict, groups: dict) -> dict:
    # Compose prompt for LLM
    prompt = f"""
Given the following relational schema (tables, columns, foreign keys) and semantic groupings, generate a JSON-LD ontology proposal. 
Infer class hierarchies, relationships, and semantic labels. Output must be JSON-LD compatible. 
Schema: {json.dumps(schema)}
Groups: {json.dumps(groups)}
"""
    try:
        if settings.OPENAI_API_KEY:
            resp = openai.ChatCompletion.create(
                model="gpt-4",
                messages=[{"role": "system", "content": "You are an expert ontology engineer."},
                          {"role": "user", "content": prompt}],
                temperature=0.2,
                api_key=settings.OPENAI_API_KEY
            )
            content = resp['choices'][0]['message']['content']
            # Try to parse JSON from LLM output
            try:
                ontology = json.loads(content)
            except Exception:
                # Fallback: extract JSON block
                import re
                match = re.search(r'\{[\s\S]*\}', content)
                if match:
                    ontology = json.loads(match.group(0))
                else:
                    raise ValueError("No JSON found in LLM output")
            return ontology, content
    except Exception as e:
        logging.warning(f"LLM ontology mapping failed: {e}")
    # Fallback: trivial mapping
    ontology = {"@context": {}, "@graph": []}
    for table, meta in schema.items():
        ontology["@graph"].append({"@id": table, "@type": "Class", "properties": [c['name'] for c in meta['columns']]})
    return ontology, "fallback"

def score_ontology_confidence(ontology: dict, schema: dict) -> float:
    # Heuristic: more classes/relations, more coverage = higher confidence
    try:
        n_classes = len(ontology.get("@graph", []))
        n_tables = len(schema)
        return min(1.0, n_classes / (n_tables + 1e-5))
    except Exception:
        return 0.5

@app.post("/propose_ontology")
def propose_ontology(schema: dict = Body(...)):
    # Stage 1: Group similar entities
    groups = group_similar_entities(schema)
    # Stage 2: LLM mapping
    ontology, llm_output = call_llm_for_ontology(schema, groups)
    # Confidence scoring
    confidence = score_ontology_confidence(ontology, schema)
    flagged = confidence < 0.8
    explanation = "LLM output used" if llm_output != "fallback" else "Fallback mapping used"
    # Save to outbox for review if flagged
    event_payload = {
        "ontology": ontology,
        "schema": schema,
        "confidence": confidence,
        "flagged_for_review": flagged,
        "explanation": explanation,
        "timestamp": datetime.utcnow().isoformat(),
        "id": str(uuid.uuid4())
    }
    enqueue_event("ontology_proposed", event_payload)
    # Optionally, push to review queue if flagged
    if flagged:
        from .review_queue import ReviewItem, submit_for_review
        review_item = ReviewItem(
            id=event_payload["id"],
            type="ontology_proposal",
            data=event_payload,
            submitted_by="system",
            timestamp=event_payload["timestamp"]
        )
        submit_for_review(review_item)
    return {"ontology": ontology, "confidence": confidence, "flagged_for_review": flagged, "explanation": explanation}


@app.post("/submit_ontology")
def submit_ontology(prop: OntologyProposal):
    # Save final ontology to a file and enqueue for graph construction
    with open("ontology.jsonld", "w") as f:
        json.dump(prop.ontology, f)
    enqueue_event("ontology_approved", {"ontology": prop.ontology, "confidence": prop.confidence, "source_schema": prop.source_schema})
    # Audit log (append to audit_log.json)
    try:
        with open("audit_log.json", "a") as f:
            f.write(json.dumps({
                "action": "submit_ontology",
                "timestamp": datetime.utcnow().isoformat(),
                "ontology_id": str(uuid.uuid4()),
                "confidence": prop.confidence,
                "user": "system"
            }) + "\n")
    except Exception as e:
        logging.warning(f"Audit log write failed: {e}")
    return {"status": "saved"}
