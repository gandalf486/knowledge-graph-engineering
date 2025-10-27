from fastapi import FastAPI, HTTPException
import logging
import json
import spacy
import asyncio
import aiohttp
import os
from .rate_limiter import TokenBucket
from storage import init_db, save_entity_with_outbox, get_entities
from blocking import lsh_block
from deduplication import deduplicate_all_blocks


from infra.logging_config import configure_json_logging
from infra.config import settings

configure_json_logging()
app = FastAPI()

nlp = spacy.load("en_core_web_sm")
init_db()

# Configurable via env
LLM_RATE_LIMIT = int(os.getenv("LLM_RATE_LIMIT", 10))
LLM_CONCURRENCY = int(os.getenv("LLM_CONCURRENCY", 5))
token_bucket = TokenBucket(tokens=LLM_RATE_LIMIT, refill_rate=LLM_RATE_LIMIT)

def extract_svo_candidates(doc):
    # Example: extract subject-verb-object candidates (simplified)
    candidates = []
    for sent in doc.sents:
        ents = [ent for ent in doc.ents if ent.start >= sent.start and ent.end <= sent.end]
        if len(ents) >= 2:
            for i in range(len(ents)):
                for j in range(i+1, len(ents)):
                    candidates.append({
                        "entities": (ents[i].text, ents[j].text),
                        "is_ambiguous": True,  # Replace with real logic
                        "sentence": sent.text
                    })
    return candidates

def combine_results(candidates, llm_results):
    # Merge deterministic and LLM results (simplified)
    results = []
    for c, llm in zip(candidates, llm_results):
        if llm:
            results.append(llm)
        else:
            results.append(c)
    return results

async def get_llm_classified_relation(session, text, entity_pair):
    if not await token_bucket.consume():
        await asyncio.sleep(1 / LLM_RATE_LIMIT)
    prompt = f"Classify the relation between '{entity_pair[0]}' and '{entity_pair[1]}' in the text: '{text}'"
    async with session.post(settings.LLM_ENDPOINT, json={"prompt": prompt}) as response:
        return await response.json()

async def process_chunk(chunk_data):
    text = chunk_data['text']
    doc = nlp(text)
    entities = [{"text": ent.text, "label": ent.label_} for ent in doc.ents]
    candidate_relations = extract_svo_candidates(doc)
    async with aiohttp.ClientSession() as session:
        tasks = []
        for rel_candidate in candidate_relations:
            if rel_candidate["is_ambiguous"]:
                tasks.append(get_llm_classified_relation(session, text, rel_candidate["entities"]))
        llm_results = await asyncio.gather(*tasks)
    final_relations = combine_results(candidate_relations, llm_results)
    # Publish to entities topic (reuse outbox pattern)
    for ent in entities:
        block = lsh_block(ent["text"])
        outbox_event = {
            "event_type": "entity_created",
            "payload": json.dumps({
                "chunk_text": text,
                "entity_text": ent["text"],
                "entity_label": ent["label"],
                "block": block
            })
        }
        save_entity_with_outbox(text, ent["text"], ent["label"], block, outbox_event)
    for rel in final_relations:
        outbox_event = {
            "event_type": "relation_created",
            "payload": json.dumps(rel)
        }
        save_entity_with_outbox(text, rel["entities"][0], rel.get("predicate", "related_to"), 0, outbox_event)
    logging.info(f"Processed chunk with {len(entities)} entities and {len(final_relations)} relations.")




# TODO: Add message queue consumer for chunk ingestion (RabbitMQ)


# The RabbitMQ consumer should call process_chunk for each message (see chunk_consumer.py)

@app.get("/entities")
def fetch_entities():
    try:
        entity_list = get_entities()
        return {"entities": [{"chunk_text": c, "entity_text": e, "entity_label": l, "block": b} for c, e, l, b in entity_list]}
    except Exception as e:
        logging.error(f"Entity fetch failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/deduplication/blocks")
def deduplication_blocks():
    try:
        dupes = deduplicate_all_blocks()
        return {"duplicates": dupes}
    except Exception as e:
        logging.error(f"Deduplication failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/health")
def health():
    return {"status": "ok"}
