from graph_compiler import GraphCompiler
@app.post("/traverse")
async def traverse(params: dict = Body(...)):
    # If AST is present, compile to query
    ast = params.get("ast")
    backend = os.getenv("GRAPH_DB_TYPE", "neo4j").lower()
    if ast:
        from retrieval_orchestrator.query_ast import QueryAST
        ast_obj = QueryAST.from_dict(ast)
        compiler = GraphCompiler(backend)
        query = compiler.compile(ast_obj)
        # Use adapter to execute
        result = graph_adapter.execute_traversal(query)
        return {"graph_matches": result}
    # fallback: mock
    return {"graph_matches": ["nodeA", "nodeB", "nodeC"]}
from fastapi import FastAPI, Body, HTTPException
import logging

from storage import init_db, save_node, get_nodes
from lifecycle import link_node_to_source, get_nodes_by_source, delete_nodes_by_source

from infra.logging_config import configure_json_logging

import os
from graphdb_interface import GraphDBInterface
from neo4j_adapter import Neo4jAdapter
from neptune_adapter import NeptuneAdapter
from infra.config import settings

configure_json_logging()
app = FastAPI()

# Factory for graph DB adapter selection
def get_graph_adapter() -> GraphDBInterface:
    db_type = os.getenv("GRAPH_DB_TYPE", "neo4j").lower()
    if db_type == "neo4j":
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "password")
        adapter = Neo4jAdapter(uri, user, password)
        adapter.connect()
        return adapter
    elif db_type == "neptune":
        endpoint = os.getenv("NEPTUNE_ENDPOINT", "localhost")
        port = int(os.getenv("NEPTUNE_PORT", "8182"))
        region = os.getenv("NEPTUNE_REGION", "us-east-1")
        access_key = os.getenv("NEPTUNE_ACCESS_KEY", "")
        secret_key = os.getenv("NEPTUNE_SECRET_KEY", "")
        adapter = NeptuneAdapter(endpoint, port, region, access_key, secret_key)
        adapter.connect()
        return adapter
    else:
        raise RuntimeError(f"Unsupported GRAPH_DB_TYPE: {db_type}")

graph_adapter = get_graph_adapter()
init_db()

@app.post("/add_entity")
async def add_entity(name: str = Body(...), label: str = Body(...), source_doc_id: int = Body(None), version: str = Body(None)):
    try:
        # Sanitize input
        if not name or not label or len(name) > 256 or len(label) > 64 or any(bad in name.lower() for bad in ["delete", "drop", "shutdown", "kill", "hack"]):
            logging.warning("Rejected harmful or invalid node addition.")
            raise HTTPException(status_code=400, detail="Invalid or harmful input")
        save_node(name, label)
        entity = {"name": name, "label": label}
        graph_adapter.add_entity(entity)
        # Link node to source document and version if provided
        if source_doc_id is not None and version is not None:
            # Find node_id (simulate by name+label for now)
            node_id = hash((name, label))
            link_node_to_source(node_id, source_doc_id, version)
        logging.info(f"Added node {name} with label {label} to graph.")
        return {"status": "ok"}
    except Exception as e:
        logging.error(f"Node addition failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
@app.post("/update_nodes_by_source")
def update_nodes_by_source(source_doc_id: int, new_version: str):
    try:
        node_ids = get_nodes_by_source(source_doc_id)
        # In a real system, update node data here
        for node_id in node_ids:
            link_node_to_source(node_id, source_doc_id, new_version)
        return {"status": "updated", "node_ids": node_ids}
    except Exception as e:
        logging.error(f"Update by source failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/delete_nodes_by_source")
def delete_nodes_by_source_endpoint(source_doc_id: int):
    try:
        delete_nodes_by_source(source_doc_id)
        # In a real system, also delete from Neo4j
        return {"status": "deleted", "source_doc_id": source_doc_id}
    except Exception as e:
        logging.error(f"Delete by source failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Garbage collection endpoint
@app.post("/garbage_collect")
def garbage_collect(orphaned_source_ids: list):
    try:
        for sid in orphaned_source_ids:
            delete_nodes_by_source(sid)
        return {"status": "garbage_collected", "orphaned_source_ids": orphaned_source_ids}
    except Exception as e:
        logging.error(f"Garbage collection failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/nodes")
def fetch_nodes():
    try:
        node_list = get_nodes()
        return {"nodes": [{"name": n, "label": l} for n, l in node_list]}
    except Exception as e:
        logging.error(f"Node fetch failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/health")
def health():
    return {"status": "ok"}
