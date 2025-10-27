from typing import List, Dict, Any, Optional
from .dag_orchestrator import DAGNode


def build_dag_from_plan(plan_steps: List[Dict[str, Any]]) -> Optional[DAGNode]:
    """
    Builds a linear DAG from a list of plan steps.
    """
    if not plan_steps:
        return None

    root = None
    prev_node = None
    for step in plan_steps:
        node = DAGNode(op=step["tool"], params=step.get("params", {}))
        if prev_node:
            prev_node.children = [node]
        else:
            root = node
        prev_node = node
    return root


def collect_leaf_results(result_node: Dict[str, Any]) -> List[Any]:
    """
    Recursively collects results from the leaf nodes of an execution result tree.
    """
    if "children" in result_node and result_node["children"]:
        return [res for child in result_node["children"] for res in collect_leaf_results(child)]
    return result_node.get("result", [])