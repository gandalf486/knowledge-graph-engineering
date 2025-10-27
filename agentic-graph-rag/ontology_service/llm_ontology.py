from fastapi import APIRouter, Body, HTTPException
import openai
from infra.config import settings
from pydantic import BaseModel
from typing import Dict, Any

router = APIRouter()

class MergeSuggestionRequest(BaseModel):
    type1: str
    type2: str

async def _call_openai(system_prompt: str, user_prompt: str, max_tokens: int) -> Dict[str, Any]:
    try:
        # In a real application, use an async client like `httpx` or `aiohttp`
        # For simplicity, we'll assume the `openai` library supports `await`
        response = await openai.ChatCompletion.acreate(
            model="gpt-4",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.2,
            max_tokens=max_tokens
        )
        return response["choices"][0]["message"]["content"]
    except Exception as e:
        # Log the error properly in a real app
        raise HTTPException(status_code=500, detail=f"LLM call failed: {e}")

@router.post("/schema_induction")
async def schema_induction(text: str = Body(..., embed=True)):
    prompt = f"Given the following corpus, propose an ontology schema (entity types, relations, properties) with confidence scores. Output as JSON.\nCorpus:\n{text}"
    content = await _call_openai("You are an ontology induction expert.", prompt, 512)
    return {"schema": content}

@router.post("/suggest_merge")
async def suggest_merge(request: MergeSuggestionRequest):
    prompt = f"Should the entity types '{request.type1}' and '{request.type2}' be merged? Justify your answer."
    content = await _call_openai("You are an ontology expert.", prompt, 256)
    return {"suggestion": content}

@router.post("/explain_relation")
async def explain_relation(relation: str = Body(..., embed=True)):
    prompt = f"Explain the relation '{relation}' in natural language."
    content = await _call_openai("You are an ontology expert.", prompt, 256)
    return {"explanation": content}
