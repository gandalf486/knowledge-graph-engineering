import json
import os

RBAC_FILE = "rbac.json"

# Example roles: viewer, editor, approver
# Example structure: {"users": {"alice": "editor", "bob": "viewer"}}

def init_rbac():
    if not os.path.exists(RBAC_FILE):
        with open(RBAC_FILE, "w") as f:
            json.dump({"users": {}}, f)

def get_user_role(username):
    with open(RBAC_FILE) as f:
        rbac = json.load(f)
    return rbac["users"].get(username, "viewer")

def set_user_role(username, role):
    with open(RBAC_FILE) as f:
        rbac = json.load(f)
    rbac["users"][username] = role
    with open(RBAC_FILE, "w") as f:
        json.dump(rbac, f)
