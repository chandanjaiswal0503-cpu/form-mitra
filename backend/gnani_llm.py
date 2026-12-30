"""Evon adapter. Provider URL/payload are configurable; local intent matching is the safe fallback."""
import os, json, httpx
from .prompts import INTENT_SYSTEM

async def detect_intent(text: str, services: list[dict]) -> dict | None:
    if os.getenv("MOCK_MODE", "true").lower() == "true" or not os.getenv("GNANI_API_KEY"):
        return None
    url = os.getenv("GNANI_BASE_URL", "https://api.gnani.ai") + os.getenv("GNANI_LLM_PATH", "/v3.3/evon/chat/completions")
    names = [{"id":s["id"],"name":s["name"].get("en",s["id"]),"aliases":s["aliases"]} for s in services]
    async with httpx.AsyncClient(timeout=float(os.getenv("GNANI_TIMEOUT_SECONDS", "20"))) as c:
        r = await c.post(url, headers={"Authorization":f"Bearer {os.environ['GNANI_API_KEY']}"}, json={"model":"evon-v3.3","messages":[{"role":"system","content":INTENT_SYSTEM.format(services=json.dumps(names,ensure_ascii=False))},{"role":"user","content":text}],"response_format":{"type":"json_object"}})
        r.raise_for_status()
        body=r.json()
        raw=body.get("choices", [{}])[0].get("message",{}).get("content", "{}")
        return json.loads(raw)
