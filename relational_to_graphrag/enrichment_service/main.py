from fastapi import FastAPI, Body
import json
import logging
from common.config import settings
from common.rate_limiter import TokenBucket
import redis

app = FastAPI()

cache = redis.Redis.from_url(settings.REDIS_URL)
token_bucket = TokenBucket(capacity=10, refill_rate=5)

@app.get('/health')
def health():
    return {"status": "ok"}

@app.post('/embed')
async def embed(text: str = Body(...)):
    # Basic cache-first embedding stub
    key = f"emb:{hash(text)}"
    val = cache.get(key)
    if val:
        return {"embedding": json.loads(val), "cached": True}
    # rate limit
    if not await token_bucket.consume():
        return {"error": "rate_limited"}
    # stub embedding
    emb = [0.0] * 768
    cache.set(key, json.dumps(emb), ex=60*60)
    return {"embedding": emb, "cached": False}
