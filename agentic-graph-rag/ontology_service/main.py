
from migration_engine import trigger_graph_migration
from rbac import init_rbac, get_user_role, set_user_role
init_rbac()

import os
import json
from datetime import datetime
from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
import openai
from infra.logging_config import configure_json_logging
from infra.config import settings
from llm_ontology import router as llm_ontology_router
from review_queue import router as review_queue_router

# File constants
VERSIONS_FILE = "ontology_versions.json"
ONTOLOGY_FILE = "ontology.json"
BRANCHES_FILE = "ontology_branches.json"

configure_json_logging()
app = FastAPI()
app.include_router(llm_ontology_router)
app.include_router(review_queue_router)

@app.get("/ontology/versions")
def list_versions():
    try:
        with open(VERSIONS_FILE) as f:
            versions = json.load(f)
        return [{"version": v["version"], "timestamp": v["timestamp"]} for v in versions]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/ontology/version/{version}")
def get_version(version: int):
    try:
        with open(VERSIONS_FILE) as f:
            versions = json.load(f)
        for v in versions:
            if v["version"] == version:
                return v
        raise HTTPException(status_code=404, detail="Version not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ontology/rollback/{version}")
def rollback_version(version: int):
    try:
        with open(VERSIONS_FILE) as f:
            versions = json.load(f)
        for v in versions:
            if v["version"] == version:
                # Overwrite current ontology
                with open(ONTOLOGY_FILE, "w") as f2:
                    json.dump(v["ontology"], f2)
                # Save as new version
                save_ontology(v["ontology"])
                return {"status": "rolled back", "version": version}
        raise HTTPException(status_code=404, detail="Version not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
## (Removed duplicate imports and app creation)
openai.api_key = getattr(settings, "OPENAI_API_KEY", "demo-key")

ONTOLOGY_FILE = "ontology.json"
BRANCHES_FILE = "ontology_branches.json"

# Initialize files if missing
if not os.path.exists(ONTOLOGY_FILE):
    with open(ONTOLOGY_FILE, "w") as f:
        json.dump({"nodes": [], "edges": []}, f)
if not os.path.exists(BRANCHES_FILE):
    with open(BRANCHES_FILE, "w") as f:
        # Default: main branch with empty history
        json.dump({"main": []}, f)

class Node(BaseModel):
    id: str
    label: str

class Edge(BaseModel):
    source: str
    target: str
    label: str

def load_ontology():
    with open(ONTOLOGY_FILE) as f:
        return json.load(f)

def save_ontology(data, branch="main"):
    # Save current ontology
    with open(ONTOLOGY_FILE, "w") as f:
        json.dump(data, f)
    # Save new version to branch
    with open(BRANCHES_FILE) as f:
        branches = json.load(f)
    if branch not in branches:
        branches[branch] = []
    version_num = (branches[branch][-1]["version"] + 1) if branches[branch] else 1
    version_entry = {
        "version": version_num,
        "timestamp": datetime.utcnow().isoformat(),
        "ontology": data
    }
    branches[branch].append(version_entry)
    with open(BRANCHES_FILE, "w") as f:
        json.dump(branches, f)

# Branch management endpoints
@app.post("/ontology/branch")
def create_branch(branch: str, from_branch: str = "main", from_version: int = None, username: str = "anonymous"):
    if get_user_role(username) not in ["editor", "approver"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    with open(BRANCHES_FILE) as f:
        branches = json.load(f)
    if branch in branches:
        raise HTTPException(status_code=400, detail="Branch already exists")
    if from_branch not in branches:
        raise HTTPException(status_code=404, detail="Source branch not found")
    if from_version is None:
        from_version = branches[from_branch][-1]["version"] if branches[from_branch] else 1
    for v in branches[from_branch]:
        if v["version"] == from_version:
            branches[branch] = [v]
            break
    else:
        raise HTTPException(status_code=404, detail="Source version not found")
    with open(BRANCHES_FILE, "w") as f:
        json.dump(branches, f)
    return {"status": "branch created", "branch": branch}

@app.post("/ontology/merge")
def merge_branch(target: str, source: str, username: str = "anonymous"):
    if get_user_role(username) != "approver":
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    with open(BRANCHES_FILE) as f:
        branches = json.load(f)
    if target not in branches or source not in branches:
        raise HTTPException(status_code=404, detail="Branch not found")
    target_versions = {v["version"] for v in branches[target]}
    old_schema = branches[target][-1]["ontology"] if branches[target] else None
    merged = False
    for v in branches[source]:
        if v["version"] not in target_versions:
            branches[target].append(v)
            merged = True
    with open(BRANCHES_FILE, "w") as f:
        json.dump(branches, f)
    # Trigger migration if merge happened
    if merged:
        new_schema = branches[target][-1]["ontology"]
        migration_result = trigger_graph_migration(new_schema, old_schema)
    else:
        migration_result = {"info": "No new versions merged"}
    return {"status": "merged", "target": target, "source": source, "migration": migration_result}

@app.post("/ontology/tag")
def tag_version(branch: str, version: int, tag: str, username: str = "anonymous"):
    if get_user_role(username) not in ["editor", "approver"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    with open(BRANCHES_FILE) as f:
        branches = json.load(f)
    if branch not in branches:
        raise HTTPException(status_code=404, detail="Branch not found")
    for v in branches[branch]:
        if v["version"] == version:
            v["tag"] = tag
            break
    else:
        raise HTTPException(status_code=404, detail="Version not found")
    with open(BRANCHES_FILE, "w") as f:
        json.dump(branches, f)
    return {"status": "tagged", "branch": branch, "version": version, "tag": tag}

# RBAC management endpoints
@app.post("/rbac/set_role")
def set_role(username: str, role: str):
    set_user_role(username, role)
    return {"status": "role set", "username": username, "role": role}

@app.get("/rbac/get_role")
def get_role(username: str):
    role = get_user_role(username)
    return {"username": username, "role": role}

@app.get("/ontology")
def get_ontology():
    return load_ontology()

@app.post("/ontology/node")
def add_node(node: Node):
    data = load_ontology()
    if any(n["id"] == node.id for n in data["nodes"]):
        raise HTTPException(status_code=400, detail="Node already exists")
    data["nodes"].append(node.dict())
    save_ontology(data)
    return {"status": "ok"}

@app.delete("/ontology/node/{node_id}")
def delete_node(node_id: str):
    data = load_ontology()
    data["nodes"] = [n for n in data["nodes"] if n["id"] != node_id]
    data["edges"] = [e for e in data["edges"] if e["source"] != node_id and e["target"] != node_id]
    save_ontology(data)
    return {"status": "ok"}

@app.post("/ontology/edge")
def add_edge(edge: Edge):
    data = load_ontology()
    if any(e["source"] == edge.source and e["target"] == edge.target and e["label"] == edge.label for e in data["edges"]):
        raise HTTPException(status_code=400, detail="Edge already exists")
    data["edges"].append(edge.dict())
    save_ontology(data)
    return {"status": "ok"}

@app.delete("/ontology/edge")
def delete_edge(source: str, target: str, label: str):
    data = load_ontology()
    data["edges"] = [e for e in data["edges"] if not (e["source"] == source and e["target"] == target and e["label"] == label)]
    save_ontology(data)
    return {"status": "ok"}

# Existing LLM-powered ontology proposal endpoint
@app.post("/propose_ontology")
async def propose_ontology(text: str = Body(...)):
    prompt = f"Extract entities and relationships as a JSON ontology from this text:\n{text[:1000]}"
    response = openai.ChatCompletion.create(
        model="gpt-4",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    ontology = response.choices[0].message.content
    return {"ontology": ontology}
