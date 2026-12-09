"""Model gateway clients and JSON response decoding."""
import json
import os
import re
import time
from typing import Any

import httpx


def json_from_model(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
    try: return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start: return json.loads(text[start:end + 1])
        raise


async def llm_json(messages: list[dict[str, Any]], model_env: str = "LLM_VISION_MODEL", timeout: float = 120) -> tuple[dict[str, Any], dict[str, Any]]:
    body = {"model": os.environ[model_env], "messages": messages, "response_format": {"type": "json_object"}}
    started = time.monotonic()
    async with httpx.AsyncClient(timeout=timeout) as client:
        res = await client.post(os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions", headers={"Authorization": "Bearer " + os.environ["LLM_API_KEY"]}, json=body)
        res.raise_for_status()
        payload = res.json()
    content = payload["choices"][0]["message"]["content"]
    usage = payload.get("usage", {})
    usage["elapsed_seconds"] = round(time.monotonic() - started, 3)
    return json_from_model(content), usage
