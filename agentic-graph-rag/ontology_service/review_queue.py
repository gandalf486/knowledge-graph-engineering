import json
import os
from datetime import datetime
from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel

REVIEW_QUEUE_FILE = "review_queue.json"
AUDIT_LOG_FILE = "audit_log.json"

# Initialize files if missing
if not os.path.exists(REVIEW_QUEUE_FILE):
    with open(REVIEW_QUEUE_FILE, "w") as f:
        json.dump([], f)
if not os.path.exists(AUDIT_LOG_FILE):
    with open(AUDIT_LOG_FILE, "w") as f:
        json.dump([], f)

router = APIRouter()

class ReviewItem(BaseModel):
    id: str
    type: str  # 'node' or 'edge'
    data: dict
    submitted_by: str
    timestamp: str
    status: str = "pending"  # pending, approved, rejected
    reviewed_by: str = None
    review_timestamp: str = None
    comments: str = None

def log_audit(action, user, item_id, item_type, status, comments=None):
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "action": action,
        "user": user,
        "item_id": item_id,
        "item_type": item_type,
        "status": status,
        "comments": comments
    }
    with open(AUDIT_LOG_FILE, "r+") as f:
        log = json.load(f)
        log.append(entry)
        f.seek(0)
        json.dump(log, f)

@router.post("/review/submit")
def submit_for_review(item: ReviewItem):
    with open(REVIEW_QUEUE_FILE, "r+") as f:
        queue = json.load(f)
        queue.append(item.dict())
        f.seek(0)
        json.dump(queue, f)
    log_audit("submit", item.submitted_by, item.id, item.type, "pending")
    return {"status": "submitted", "item_id": item.id}

@router.get("/review/queue")
def get_review_queue():
    with open(REVIEW_QUEUE_FILE) as f:
        queue = json.load(f)
    return queue

@router.post("/review/approve")
def approve_item(item_id: str, reviewer: str, comments: str = None):
    with open(REVIEW_QUEUE_FILE, "r+") as f:
        queue = json.load(f)
        for item in queue:
            if item["id"] == item_id:
                item["status"] = "approved"
                item["reviewed_by"] = reviewer
                item["review_timestamp"] = datetime.utcnow().isoformat()
                item["comments"] = comments
                log_audit("approve", reviewer, item_id, item["type"], "approved", comments)
                break
        else:
            raise HTTPException(status_code=404, detail="Item not found")
        f.seek(0)
        json.dump(queue, f)
    return {"status": "approved", "item_id": item_id}

@router.post("/review/reject")
def reject_item(item_id: str, reviewer: str, comments: str = None):
    with open(REVIEW_QUEUE_FILE, "r+") as f:
        queue = json.load(f)
        for item in queue:
            if item["id"] == item_id:
                item["status"] = "rejected"
                item["reviewed_by"] = reviewer
                item["review_timestamp"] = datetime.utcnow().isoformat()
                item["comments"] = comments
                log_audit("reject", reviewer, item_id, item["type"], "rejected", comments)
                break
        else:
            raise HTTPException(status_code=404, detail="Item not found")
        f.seek(0)
        json.dump(queue, f)
    return {"status": "rejected", "item_id": item_id}

@router.get("/audit/log")
def get_audit_log():
    with open(AUDIT_LOG_FILE) as f:
        log = json.load(f)
    return log
