from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
import asyncio
import json
from dag_orchestrator import DAGOrchestrator
from ltr_fusion import LTRFusionModel, extract_features
from llm_agent import LLMPlanner
from infra.logging_config import configure_json_logging
from .utils import build_dag_from_plan, collect_leaf_results
from infra.config import settings

configure_json_logging()
app = FastAPI()

@app.post("/query_stream")
async def query_stream(request: Request):
    body = await request.json()
    query = body.get("query")
    if not query:
        yield json.dumps({"error": "No query provided"})
        return
    tools = [
        {"name": "vector_search", "description": "Semantic search over embeddings."},
        {"name": "graph_traversal", "description": "Traverse the knowledge graph for related entities."},
        {"name": "filter_by_metadata", "description": "Filter results by metadata (e.g., recency, type)."}
    ]
    planner = LLMPlanner()
    plan = await planner.plan(query, tools)
    dag = build_dag_from_plan(plan.get("steps", []))
    orchestrator = DAGOrchestrator()
    async def event_stream():
        result = orchestrator.execute(dag)
        for trace in orchestrator.execution_trace:
            yield f"data: {json.dumps(trace)}\n\n"

        leaf_results = collect_leaf_results(result)
        ltr = LTRFusionModel()
        scored = []
        for r in leaf_results:
            features = extract_features(r)
            score = ltr.predict(features)
            r["ltr_score"] = score
            scored.append(r)
        pruned = [r for r in scored if r["ltr_score"] >= 0.5]
        pruned = sorted(pruned, key=lambda x: -x["ltr_score"])
        yield f"data: {json.dumps({'final_results': pruned[:5]})}\n\n"
    return StreamingResponse(event_stream(), media_type="text/event-stream")
