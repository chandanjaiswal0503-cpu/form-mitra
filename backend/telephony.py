from fastapi import APIRouter, Request
router=APIRouter()

@router.post("/telephony/{provider}")
async def webhook(provider: str, request: Request):
    payload=await request.json() if "application/json" in request.headers.get("content-type","") else dict(await request.form())
    # Provider-neutral webhook stub; production integration should validate signatures.
    return {"provider":provider,"received":True,"message":"Namaste. Form Mitra phone demo is ready. Please speak after the tone.","mock":True,"payload_keys":list(payload.keys())}
