# Canonical Query AST definition for graph traversals and property filters
# Used by retrieval_orchestrator and graph_service

from typing import List, Dict, Any

class QueryAST:
    def __init__(self, root_op: str, params: Dict[str, Any], children: List['QueryAST'] = None):
        self.root_op = root_op
        self.params = params
        self.children = children or []

    def to_dict(self):
        return {
            "op": self.root_op,
            "params": self.params,
            "children": [c.to_dict() for c in self.children]
        }

    @staticmethod
    def from_dict(d):
        return QueryAST(
            root_op=d["op"],
            params=d["params"],
            children=[QueryAST.from_dict(c) for c in d.get("children", [])]
        )
