"""Gnani Prisma adapter; live audio payload mapping can be adjusted in one place."""
import os, httpx

async def transcribe(audio: bytes, sample_rate: int = 16000, language: str = "auto") -> str:
    if os.getenv("MOCK_MODE", "true").lower() == "true":
        return ""
    url=os.getenv("GNANI_BASE_URL","https://api.gnani.ai")+os.getenv("GNANI_STT_PATH","/v2.5/prisma/transcribe")
    async with httpx.AsyncClient(timeout=float(os.getenv("GNANI_TIMEOUT_SECONDS","20"))) as c:
        r=await c.post(url,headers={"Authorization":f"Bearer {os.environ['GNANI_API_KEY']}"},files={"audio":("speech.wav",audio,"audio/wav")},data={"sample_rate":sample_rate,"language":language,"model":"prisma-v2.5"})
        r.raise_for_status()
        return r.json().get("text","")
