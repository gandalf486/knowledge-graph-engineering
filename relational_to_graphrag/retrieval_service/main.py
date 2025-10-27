from fastapi import FastAPI, Body, HTTPException, Request
from fastapi.responses import StreamingResponse
import redis
import json
import asyncio
from common.config import settings

app = FastAPI()
cache = redis.Redis.from_url(settings.REDIS_URL)

@app.get('/health')
def health():
    return {"status": "ok"}

async def event_stream(plan):
    # stream placeholder steps
    for i, step in enumerate(plan.get('steps', [])):
        yield f"data: {json.dumps({'step': i, 'tool': step['tool']})}\n\n"
        await asyncio.sleep(0.5)

@app.post('/query')
async def query_router(query: str = Body(...)):
    # Use cache or plan LLM to build plan (stub)
    plan = cache.get(f"plan:{query}")
    if plan:
        plan = json.loads(plan)
    else:
        plan = {"steps": [{"tool": "vector_search"}, {"tool": "graph_traversal"}], "output": "results"}
        cache.set(f"plan:{query}", json.dumps(plan), ex=3600)
    return StreamingResponse(event_stream(plan), media_type='text/event-stream')
