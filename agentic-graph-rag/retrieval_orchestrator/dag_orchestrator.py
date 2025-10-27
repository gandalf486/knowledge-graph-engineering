
import logging
import requests
import os
from infra.config import settings

class DAGNode:
    def __init__(self, op, params, children=None, fallback=None):
        self.op = op  # e.g., 'vector_search', 'graph_traversal', 'filter'
        self.params = params
        self.children = children or []
        self.fallback = fallback  # Optional fallback node

class DAGOrchestrator:
    def __init__(self):
        self.execution_trace = []
        self.failure_count = 0
        self.circuit_open = False
        self.circuit_threshold = 3
        self.circuit_reset_after = 60  # seconds
        self.last_failure_time = None

    def execute(self, node):
        import time
        if self.circuit_open:
            if self.last_failure_time and (time.time() - self.last_failure_time > self.circuit_reset_after):
                self.circuit_open = False
                self.failure_count = 0
            else:
                logging.error("Circuit breaker is open. Skipping execution.")
                return {"error": "Circuit breaker open"}
        try:
            result = self._run_op(node.op, node.params)
            self.execution_trace.append({"op": node.op, "params": node.params, "result": result, "status": "success"})
            child_results = []
            for child in node.children:
                child_results.append(self.execute(child))
            self.failure_count = 0  # reset on success
            return {"result": result, "children": child_results}
        except Exception as e:
            logging.error(f"DAG node {node.op} failed: {e}")
            self.execution_trace.append({"op": node.op, "params": node.params, "error": str(e), "status": "failed"})
            self.failure_count += 1
            self.last_failure_time = time.time()
            if self.failure_count >= self.circuit_threshold:
                self.circuit_open = True
                logging.error("Circuit breaker tripped!")
            if node.fallback:
                return self.execute(node.fallback)
            return {"error": str(e)}

    def _run_op(self, op, params):
        # Live tool calls to microservices
        if op == "vector_search":
            url = settings.EMBEDDING_SERVICE_URL + "/search"
            try:
                resp = requests.post(url, json=params, timeout=10)
                resp.raise_for_status()
                return resp.json()
            except Exception as e:
                raise Exception(f"vector_search failed: {e}")
        elif op == "graph_traversal":
            url = settings.GRAPH_SERVICE_URL + "/traverse"
            try:
                resp = requests.post(url, json=params, timeout=10)
                resp.raise_for_status()
                return resp.json()
            except Exception as e:
                raise Exception(f"graph_traversal failed: {e}")
        elif op == "filter_by_metadata":
            # For demo, just echo params; in production, call a metadata service
            return {"filtered": params}
        else:
            raise Exception(f"Unknown op: {op}")
