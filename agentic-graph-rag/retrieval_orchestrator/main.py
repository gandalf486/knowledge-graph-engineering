from fastapi import FastAPI, Body, HTTPException
import logging

from infra.logging_config import configure_json_logging

from dag_orchestrator import DAGOrchestrator
from ltr_fusion import LTRFusionModel, extract_features
from llm_agent import LLMPlanner
from .utils import build_dag_from_plan, collect_leaf_results


from infra.config import settings

configure_json_logging()
app = FastAPI()

@app.post("/query")
async def query_router(query: str = Body(...)):
    try:
        # Sanitize input
        if not query or len(query) > 1000 or any(bad in query.lower() for bad in ["delete", "drop", "shutdown", "kill", "hack"]):
            logging.warning("Rejected harmful or invalid query.")
            raise HTTPException(status_code=400, detail="Invalid or harmful query")
        logging.info(f"Received query: {query}")

        # Define available tools for the agentic planner
        tools = [
            {"name": "vector_search", "description": "Semantic search over embeddings."},
            {"name": "graph_traversal", "description": "Traverse the knowledge graph for related entities."},
            {"name": "filter_by_metadata", "description": "Filter results by metadata (e.g., recency, type)."}
        ]
        planner = LLMPlanner()
        plan = await planner.plan(query, tools)

        dag = build_dag_from_plan(plan.get("steps", []))
        orchestrator = DAGOrchestrator()
        result = orchestrator.execute(dag)
        leaf_results = collect_leaf_results(result)
        # Feature extraction and LTR ranking
        ltr = LTRFusionModel()
        # ltr.load("ltr_model.pkl")  # Uncomment if using a real model
        scored = []
        for r in leaf_results:
            features = extract_features(r)
            score = ltr.predict(features)
            r["ltr_score"] = score
            scored.append(r)
        # Confidence-based pruning (threshold = 0.5 for demo)
        pruned = [r for r in scored if r["ltr_score"] >= 0.5]
        pruned = sorted(pruned, key=lambda x: -x["ltr_score"])
        return {
            "query": query,
            "top_results": pruned[:5],
            "execution_trace": orchestrator.execution_trace
        }
    except Exception as e:
        logging.error(f"Query failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/health")
def health():
    return {"status": "ok"}
