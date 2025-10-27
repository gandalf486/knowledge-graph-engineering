

import os
from typing import List, Dict, Any
import aiohttp
import json
import logging
import jsonschema
import redis
import hashlib
from .query_ast import QueryAST


class LLMPlanner:
    def __init__(self, api_key: str = None, endpoint: str = None, redis_url: str = None):
        self.api_key = api_key or os.getenv("LLM_API_KEY", "demo-key")
        self.endpoint = endpoint or os.getenv("LLM_API_ENDPOINT", "http://localhost:8000/v1/completions")
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.redis = redis.Redis.from_url(self.redis_url, decode_responses=True)

    async def plan(self, user_query: str, tools: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Sends a meta-prompt to the LLM and returns the parsed DAG plan as a dict. Uses Redis cache for plan reuse.
        """
        cache_key = self._make_cache_key(user_query, tools)
        cached = self.redis.get(cache_key)
        if cached: # Try to use cache first
            logging.info(f"Found cached plan for query: {user_query}")
            return self._load_and_validate_plan(cached)

        llm_output = await self._get_plan_from_llm(user_query, tools)
        plan = self._load_and_validate_plan(llm_output)
        self.redis.set(cache_key, llm_output, ex=3600) # Cache the raw string
        return plan

    async def _get_plan_from_llm(self, user_query: str, tools: List[Dict[str, Any]]) -> str:
        meta_prompt = self._build_meta_prompt(user_query, tools)
        payload = self._build_llm_payload(meta_prompt)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(self.endpoint, headers=headers, json=payload, timeout=30) as response:
                    response.raise_for_status()
                    content = await response.json()
                    # OpenAI/Gemini style: get the text content
                    return content["choices"][0]["message"]["content"]
            except Exception as e:
                logging.error(f"LLMPlanner failed: {e}")
                raise RuntimeError("Failed to get/parse LLM plan")

    def _load_and_validate_plan(self, plan_str: str) -> Dict[str, Any]:
        try:
            plan = json.loads(plan_str)
            self._validate_plan_schema(plan)
            self._validate_ast_in_plan(plan)
            # Convert graph steps to QueryAST if present
            for step in plan.get("steps", []):
                if step["tool"] == "graph_traversal" and "ast" in step["params"]:
                    step["params"]["ast"] = QueryAST.from_dict(step["params"]["ast"])
            return plan
        except (json.JSONDecodeError, ValueError, jsonschema.ValidationError) as e:
            logging.warning(f"Invalid plan, ignoring: {e}")
            raise RuntimeError("Failed to parse or validate LLM plan")

    def _make_cache_key(self, user_query, tools):
        key = json.dumps({"query": user_query, "tools": tools}, sort_keys=True)
        return "llmplan:" + hashlib.sha256(key.encode()).hexdigest()

    def _validate_ast_in_plan(self, plan: dict):
        # For each step, if tool is graph_traversal and ast param exists, validate AST schema
        for step in plan.get("steps", []):
            if step["tool"] == "graph_traversal" and "ast" in step["params"]:
                self._validate_ast_node(step["params"]["ast"])

    def _validate_ast_node(self, node: dict):
        if not isinstance(node, dict) or "op" not in node or "params" not in node:
            raise ValueError(f"Invalid AST node schema: {node}")
        for child in node.get("children", []):
            self._validate_ast_node(child)

    def _validate_plan_schema(self, plan: dict):
        schema = {
            "type": "object",
            "properties": {
                "steps": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "tool": {"type": "string"},
                            "params": {"type": "object"}
                        },
                        "required": ["tool", "params"]
                    }
                },
                "output": {"type": "string"}
            },
            "required": ["steps", "output"]
        }
        jsonschema.validate(plan, schema)

    def _build_meta_prompt(self, user_query: str, tools: List[Dict[str, Any]]) -> str:
        tool_desc = "\n".join([f"- {t['name']}: {t['description']}" for t in tools])
        prompt = f"""
You are an expert agentic planner. Given a user query and a set of available tools, output a JSON plan for a multi-step retrieval DAG. 
User Query: {user_query}
Available Tools:\n{tool_desc}
Output JSON schema:\n{{\n  'steps': [{{'tool': str, 'params': dict}}],\n  'output': str\n}}
Respond with only the JSON.
"""
        return prompt
