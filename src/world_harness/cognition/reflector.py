"""Build reflection requests and normalize relationship and mood changes."""
import json

from .gateway import llm_json


def clamp(value, low, high):
    return max(low, min(high, value))


async def reflect(animal, memories, rels, prompt, thought):
    payload = {"animal": dict(animal) if animal else {}, "memories": [dict(x) for x in memories], "relationships": [dict(x) for x in rels]}
    result, usage = await llm_json([{"role":"system","content":prompt},{"role":"user","content":json.dumps(payload,ensure_ascii=False,default=str)}])
    thought = str(result.get("thought") or thought)[:300]
    valid_targets = {r["other_id"] for r in rels}; candidate = result.get("target_id")
    target_id = int(candidate) if candidate and int(candidate) in valid_targets else None
    impression = str(result.get("impression") or "")[:300]
    affinity_delta = clamp(float(result.get("affinity_delta", 0)), -.03, .03) if target_id else 0
    mood_delta = clamp(float(result.get("mood_delta", 0)), -2, 2)
    source = "llm"
    return thought, target_id, impression, affinity_delta, mood_delta, source, usage
