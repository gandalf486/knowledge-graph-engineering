@app.post("/search")
async def search(query: str = Body(...)):
    # TODO: Replace with real vector search logic
    # For now, return mock results
    if not query or len(query) > 1000:
        raise HTTPException(status_code=400, detail="Invalid query")
    return {"semantic_matches": ["doc1", "doc2", "doc3"]}

from fastapi import FastAPI, Body, HTTPException
import logging
import asyncio
import os
import openai
from storage import init_db, save_embedding, get_embeddings
import json
from cache import EmbeddingCache
from infra.logging_config import configure_json_logging
from infra.config import settings

configure_json_logging()
app = FastAPI()

openai.api_key = getattr(settings, "OPENAI_API_KEY", "demo-key")
init_db()
cache = EmbeddingCache()

# Leaky bucket for rate limiting
class LeakyBucket:
    def __init__(self, rate, capacity):
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last = asyncio.get_event_loop().time()
        self.lock = asyncio.Lock()

    async def consume(self, n=1):
        async with self.lock:
            now = asyncio.get_event_loop().time()
            elapsed = now - self.last
            self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
            self.last = now
            if self.tokens >= n:
                self.tokens -= n
                return True
            return False

LEAKY_BUCKET_RATE = float(os.getenv("EMBEDDING_RATE", 10))
LEAKY_BUCKET_CAPACITY = int(os.getenv("EMBEDDING_CAPACITY", 20))
leaky_bucket = LeakyBucket(rate=LEAKY_BUCKET_RATE, capacity=LEAKY_BUCKET_CAPACITY)


@app.post("/embed")
async def embed(text: str = Body(...), high_value: bool = Body(False)):
    try:
        # Sanitize input
        if not text or len(text) > 10000 or any(bad in text.lower() for bad in ["delete database", "drop table", "shutdown", "kill", "hack"]):
            logging.warning("Rejected harmful or invalid embedding request.")
            raise HTTPException(status_code=400, detail="Invalid or harmful input")
        cached = cache.get(text)
        if cached:
            return {"embedding": cached, "cached": True}
        # Leaky bucket rate limiting
        if not await leaky_bucket.consume():
            await asyncio.sleep(1 / LEAKY_BUCKET_RATE)
        # Tiered model: use open-source for bulk, premium for high-value
        if high_value:
            response = openai.Embedding.create(
                input=text,
                model="text-embedding-ada-002"
            )
            embedding = response["data"][0]["embedding"]
        else:
            # Placeholder for open-source model (replace with real call)
            embedding = [0.0] * 768
        cache.set(text, embedding)
        save_embedding(text, json.dumps(embedding))
        logging.info(f"Generated embedding for text of length {len(text)}.")
        return {"embedding": embedding, "cached": False}
    except Exception as e:
        logging.error(f"Embedding failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


# Async batch endpoint
@app.post("/embed_batch")
async def embed_batch(texts: list = Body(...), high_value: bool = Body(False)):
    try:
        if not isinstance(texts, list) or not texts:
            raise HTTPException(status_code=400, detail="Input must be a non-empty list of texts")
        results = []
        tasks = []
        for text in texts:
            tasks.append(embed(text=text, high_value=high_value))
        # Run in parallel, but respect leaky bucket
        results = await asyncio.gather(*tasks)
        return {"results": results}
    except Exception as e:
        logging.error(f"Batch embedding failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/embeddings")
def fetch_embeddings():
    try:
        emb_list = get_embeddings()
        return {"embeddings": [{"text": t, "embedding": json.loads(e)} for t, e in emb_list]}
    except Exception as e:
        logging.error(f"Embedding fetch failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/health")
def health():
    return {"status": "ok"}
