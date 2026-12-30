"""Gnani Timbre adapter. Browser TTS is used in mock mode."""
import os, httpx

async def synthesize(text: str, language: str = "hi") -> bytes | None:
    if os.getenv("MOCK_MODE", "true").lower() == "true": return None
    url=os.getenv("GNANI_BASE_URL","https://api.gnani.ai")+os.getenv("GNANI_TTS_PATH","/v2.5/timbre/synthesize")
    async with httpx.AsyncClient(timeout=float(os.getenv("GNANI_TIMEOUT_SECONDS","20"))) as c:
        async with c.stream("POST",url,headers={"Authorization":f"Bearer {os.environ['GNANI_API_KEY']}"},json={"model":"timbre-v2.5","text":text,"language":language,"stream":True,"sample_rate":16000}) as r:
            r.raise_for_status()
            chunks=[]
            async for chunk in r.aiter_bytes(): chunks.append(chunk)
            return b"".join(chunks)
