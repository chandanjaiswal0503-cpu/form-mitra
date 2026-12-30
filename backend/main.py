import os, time, base64, logging
from collections import defaultdict
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from .service_lookup import all_services, get_service
from .intents import match_intent
from .slot_filler import extract_slots
from .audio_utils import pcm16_mono, resample_pcm16, vad_active, pcm16_wav
from . import gnani_llm, gnani_stt, gnani_tts
from .telephony import router as telephony_router

load_dotenv()
logging.basicConfig(level=logging.INFO)
app=FastAPI(title="Form Mitra",version="1.0.0")
origins=os.getenv("APP_ORIGINS","http://localhost:5173").split(",")
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
app.include_router(telephony_router)
METRICS=defaultdict(list)
COUNTERS=defaultdict(int)
SESSIONS={}
DISCLAIMER="Final decision is by the government office."
LANGS={"hi":"Hindi","hinglish":"Hinglish","kn":"Kannada","ta":"Tamil","te":"Telugu","mr":"Marathi","en":"English"}

def words(s): return len(s.split())
def short_chunks(text: str, limit=24):
    # Split on sentence boundaries first, then on spaces; spoken chunks stay short.
    parts=[]
    for sentence in text.replace(";", ".").split("."):
        sentence=sentence.strip()
        if not sentence: continue
        w=sentence.split()
        while len(w)>limit:
            parts.append(" ".join(w[:limit])); w=w[limit:]
        if w: parts.append(" ".join(w)+".")
    return parts

def localized(service,lang):
    return service.get("name",{}).get(lang,service["name"].get("en",service["id"]))

def simple_reply(text, state):
    q=text.casefold()
    if any(x in q for x in ["otp","ओटीपी","ಓಟಿಪಿ","otp"]):
        return {"kind":"safety","chunks":["OTP किसी को मत बताइए, सरकारी कर्मचारी या एजेंट को भी नहीं। पैसे माँगने पर पहले आधिकारिक पोर्टल पर शुल्क जाँचें.",DISCLAIMER],"next":"क्या आप सेवा का नाम बताना चाहेंगे?"}
    if any(x in q for x in ["repeat","फिर से","दोहराओ","ಮತ್ತೆ ಹೇಳಿ","மீண்டும்","మళ్ళీ"]):
        return {"kind":"reply","chunks":state.get("last_chunks",["अभी बताने के लिए कोई जानकारी नहीं है.",DISCLAIMER]),"next":"कौन सा हिस्सा फिर सुनना है?"}
    if any(x in q for x in ["slower","धीरे","ಮೆಲ್ಲಗೆ","மெதுவாக","నెమ్మదిగా"]):
        return {"kind":"reply","chunks":state.get("last_chunks",["मैं धीरे बोलूँगा.",DISCLAIMER]),"slow":True,"next":"क्या मैं अगला हिस्सा बताऊँ?"}
    if any(x in q for x in ["documents nahi","document nahi","missing document","दस्तावेज नहीं","ಕಾಗದ ಇಲ್ಲ","ஆவணம் இல்லை","పత్రం లేదు"]):
        service=get_service(state.get("service_id",""))
        if service:
            return {"kind":"facts","chunks":[*short_chunks("इस सेवा में स्वीकार होने वाले दूसरे प्रमाण राज्य और मामले के अनुसार बदलते हैं. "+service["documents"][0]),DISCLAIMER],"next":"कृपया आधिकारिक सूची दिखाने के लिए कहें या CSC/ग्राम पंचायत से पूछें."}
    if any(x in q for x in ["kaunsa office","कौन सा ऑफिस","office","ಎಲ್ಲಿ ಕಚೇರಿ","அலுவலகம்","కార్యాలయం"]): state["section"]="where"
    elif any(x in q for x in ["next","अगला","ಮುಂದೆ","அடுத்து","తర్వాత"]): state["section"]=state.get("section","documents")
    else: return None
    return None

async def handle_text(text: str, state: dict, chosen_lang="hi"):
    started=time.perf_counter(); q=text.strip()
    state["turn_count"]=state.get("turn_count",0)+1
    # Language from selected UI or first-script detection.
    lang=chosen_lang
    for code,chars in [("kn","ಕರ್ನಾಟಕಆದಾಯ"),("ta","தமிழ்நாடு"),("te","తెలంగాణఆదాయ"),("mr","महाराष्ट्र"),("hi","मुझेआयप्रमाण")]:
        if any(c in q for c in chars): lang=code; break
    state["lang"]=lang
    slots=extract_slots(q); state.setdefault("slots",{}).update(slots)
    scam=any(x in q.casefold() for x in ["otp","ओटीपी","ಓಟಿಪಿ"]) or (any(x in q.casefold() for x in ["agent","एजेंट","ಅಜೆಂಟ್"]) and any(x in q.casefold() for x in ["money","पैसे","paisa","paise","charge","fee"]))
    if scam:
        service=get_service(state.get("service_id",""))
        if not service:
            candidate=match_intent(q).get("service_id")
            service=get_service(candidate) if candidate else None
            if service: state["service_id"]=service["id"]
        chunks=["OTP किसी को मत बताइए, सरकारी कर्मचारी या एजेंट को भी नहीं."]
        if service: chunks.extend(short_chunks("इस सेवा की सूची में शुल्क: "+service["fee"]))
        else: chunks.append("एजेंट पैसे माँगे तो रुकें और आधिकारिक पोर्टल पर शुल्क जाँचें.")
        chunks.append(DISCLAIMER)
        state["last_chunks"]=chunks
        return {"kind":"safety","chunks":chunks,"next":"सेवा का नाम बताइए ताकि आधिकारिक शुल्क दिखा सकूँ.","language":lang,"service_id":state.get("service_id"),"slots":state["slots"],"transcript":q}
    if state.get("service_id"):
        cmd=simple_reply(q,state)
        if cmd:
            state["last_chunks"]=cmd["chunks"]
            return {**cmd,"language":lang,"service_id":state.get("service_id"),"slots":state.get("slots",{}),"transcript":q}
    intent=None
    if not state.get("service_id"):
        try: intent=await gnani_llm.detect_intent(q,all_services())
        except Exception as ex: logging.warning("Evon fallback: %s",ex)
        intent=intent if intent and intent.get("service_id") in {s["id"] for s in all_services()} else match_intent(q)
        sid=intent.get("service_id"); conf=float(intent.get("confidence",0))
        if not sid or conf<.60:
            unsupported=["passport","driving licence","driver license","electricity connection","gas connection","scholarship application"]
            if any(term in q.casefold() for term in unsupported):
                chunks=["इस काम की जाँची हुई जानकारी मेरे पास नहीं है. नज़दीकी CSC या ग्राम पंचायत से पूछें.",DISCLAIMER]
                state["last_chunks"]=chunks; COUNTERS["fallbacks"]+=1
                return {"kind":"fallback","chunks":chunks,"next":"वहाँ आधिकारिक सूची और सही कार्यालय पूछें.","language":lang,"service_id":None,"slots":state["slots"],"transcript":q,"confidence":conf}
            options="राशन कार्ड या आय प्रमाण पत्र — इनमें से कौन सा काम है?" if lang in ("hi","hinglish") else "Which service do you need: ration card or income certificate?"
            chunks=[options,DISCLAIMER]
            state["last_chunks"]=chunks
            return {"kind":"clarify","chunks":chunks,"next":"सेवा का नाम बताइए.","language":lang,"service_id":None,"slots":state["slots"],"transcript":q,"confidence":conf}
        state["service_id"]=sid; service=get_service(sid)
        greet="नमस्ते, मैं फॉर्म मित्र हूँ. मैं सरकारी सेवा की जानकारी आसान भाषा में बताऊँगा." if lang in ("hi","hinglish") else f"Hello, I can help with {localized(service,lang)}."
        if not state["slots"].get("state") and service["state"]!="central":
            chunks=[greet,"आप किस राज्य में आवेदन करना चाहते हैं? केवल समर्थित राज्य की जानकारी दूँगा.",DISCLAIMER]
            state["section"]="ask_state"; state["last_chunks"]=chunks
            return {"kind":"question","chunks":chunks,"next":"राज्य का नाम बताइए.","language":lang,"service_id":sid,"slots":state["slots"],"transcript":q,"confidence":conf}
    service=get_service(state.get("service_id",""))
    if not service:
        return {"kind":"fallback","chunks":["इस सेवा की जाँची हुई जानकारी मेरे पास नहीं है. नज़दीकी CSC या ग्राम पंचायत से पूछें.",DISCLAIMER],"next":"वहाँ आधिकारिक सूची और सही कार्यालय पूछें.","language":lang,"service_id":None,"slots":state.get("slots",{}),"transcript":q}
    if state.get("section")=="ask_state" and "state" not in state["slots"]:
        chunks=["इस राज्य की जाँची हुई जानकारी पहचान नहीं पाई. नज़दीकी CSC या ग्राम पंचायत से पूछें.",DISCLAIMER]
        state["last_chunks"]=chunks; COUNTERS["fallbacks"]+=1
        return {"kind":"fallback","chunks":chunks,"next":"राज्य का आधिकारिक पोर्टल या कार्यालय पूछें.","language":lang,"service_id":service["id"],"slots":state["slots"],"transcript":q}
    if "state" in state["slots"] and service["state"] not in ("central",state["slots"]["state"]):
        res={"kind":"fallback","chunks":[f"{state['slots']['state']} के लिए इस सेवा की जाँची हुई जानकारी नहीं है. नज़दीकी CSC या ग्राम पंचायत से पूछें.",DISCLAIMER],"next":"आधिकारिक राज्य पोर्टल पर सूची जाँचें.","language":lang,"service_id":service["id"],"slots":state["slots"],"transcript":q}
        state["last_chunks"]=res["chunks"]; COUNTERS["fallbacks"]+=1; return res
    question=None
    if service["id"]=="ration_card" and not state["slots"].get("request_type"):
        question="नया राशन कार्ड, सदस्य जोड़ना, या सुधार — इनमें से क्या करना है?"
    elif service["id"]=="aadhaar_update" and not state["slots"].get("update_type"):
        question="आधार में मोबाइल नंबर बदलना है या पता?"
    elif service["id"]=="social_pension" and not state["slots"].get("pension_type"):
        question="आप वृद्धावस्था पेंशन पूछ रहे हैं या विधवा पेंशन?"
    if question:
        chunks=[question,DISCLAIMER]; state["last_chunks"]=chunks
        return {"kind":"question","chunks":chunks,"next":"एक विकल्प बताइए.","language":lang,"service_id":service["id"],"slots":state["slots"],"transcript":q}
    if service["id"]=="pan_voter_id" and not any(t in q.casefold() for t in ["pan","पैन","voter","मतदाता","ಮತದಾರ","ವாக்காளர்","ఓటర్"]):
        chunks=["आपको PAN कार्ड चाहिए या Voter ID? दोनों की प्रक्रिया अलग है.",DISCLAIMER]
        state["last_chunks"]=chunks
        return {"kind":"clarify","chunks":chunks,"next":"PAN या Voter ID कहें.","language":lang,"service_id":service["id"],"slots":state["slots"],"transcript":q}
    section=state.get("section","documents")
    keys={"documents":("दस्तावेज़","documents"),"steps":("कदम","steps"),"where":("कहाँ आवेदन करें","where_to_apply"),"fee":("शुल्क और समय","fee")}
    order=["documents","steps","where","fee"]
    if section=="ask_state": section="documents"
    ix=order.index(section) if section in order else 0
    title=keys[section][0]
    if section=="documents": body=" ".join(service["documents"])
    elif section=="steps": body=" ".join(service["steps"])
    elif section=="where":
        helpline=re.sub(r"\d",lambda m:m.group(0)+" ",service["helpline"])
        body=service["where_to_apply"]["offline"]+" आधिकारिक पोर्टल का लिंक स्रोत सूची में है. हेल्पलाइन: "+helpline
    else: body=service["fee"]+" समय: "+service["typical_time"]
    chunks=short_chunks(f"{title}: {body}")
    next_label=["कदम","कहाँ आवेदन करें","शुल्क और समय","अगला कदम"][ix]
    state["section"]=order[min(ix+1,len(order)-1)]
    chunks.append(DISCLAIMER)
    if len(chunks)>4: chunks=chunks[:3]+["और सुनने के लिए ‘अगला’ कहें.",DISCLAIMER]
    state["last_chunks"]=chunks
    if section=="fee": METRICS["turns"].append(state["turn_count"])
    METRICS["response_seconds"].append(time.perf_counter()-started)
    source_urls=[service["source_url"]]
    source_urls.extend(re.findall(r"https?://[^\s]+",service["where_to_apply"].get("portal","")))
    source_urls=list(dict.fromkeys(u.rstrip(".,;") for u in source_urls))
    return {"kind":"facts","chunks":chunks,"next":f"{next_label} सुनने के लिए ‘अगला’ कहें.","language":lang,"service_id":service["id"],"service_name":localized(service,lang),"slots":state["slots"],"sources":source_urls,"transcript":q,"confidence":intent.get("confidence") if intent else None}

@app.get("/health")
async def health(): return {"ok":True,"mock_mode":os.getenv("MOCK_MODE","true").lower()=="true"}
@app.get("/api/services")
async def services(): return [{"id":s["id"],"name":s["name"],"state":s["state"],"source_url":s["source_url"]} for s in all_services()]
@app.get("/api/services/{service_id}")
async def service_detail(service_id: str):
    return get_service(service_id) or {"error":"service_not_found"}
@app.get("/api/metrics")
async def metrics(): return {"stt_latency_ms_avg":round(sum(METRICS["stt_ms"])/max(1,len(METRICS["stt_ms"]))),"tts_latency_ms_avg":round(sum(METRICS["tts_ms"])/max(1,len(METRICS["tts_ms"]))),"turns_to_completion":round(sum(METRICS["turns"])/max(1,len(METRICS["turns"]))),"fallback_rate":round(COUNTERS["fallbacks"]/max(1,COUNTERS["requests"]),3)}
@app.websocket("/ws/voice")
async def voice(ws: WebSocket):
    await ws.accept(); sid=str(id(ws)); state={"slots":{}}
    try:
        while True:
            payload=await ws.receive_json(); COUNTERS["requests"]+=1
            if payload.get("type")=="reset": state={"slots":{}}; await ws.send_json({"type":"reset"}); continue
            text=payload.get("text","")
            if payload.get("audio"):
                t=time.perf_counter()
                try:
                    audio=base64.b64decode(payload["audio"])
                    sample_rate=int(payload.get("sample_rate",16000))
                    if payload.get("audio_encoding")=="pcm16":
                        channels=int(payload.get("channels",1)); mono=pcm16_mono(audio,channels)
                        audio=resample_pcm16(mono,sample_rate,16000)
                        if not vad_active(audio): audio=b""
                        else: audio=pcm16_wav(audio,16000)
                    if audio and not text: text=await gnani_stt.transcribe(audio,16000,payload.get("language","auto"))
                except Exception: text=""
                METRICS["stt_ms"].append((time.perf_counter()-t)*1000)
            if not text:
                await ws.send_json({"type":"response","result":{"kind":"fallback","chunks":["आवाज़ साफ़ नहीं सुनाई दी. कृपया फिर बोलें या लिखें.",DISCLAIMER],"next":"फिर कोशिश करें.","language":payload.get("language","hi"),"slots":state["slots"]}}); continue
            result=await handle_text(text,state,payload.get("language","hi"))
            if result["kind"]=="fallback": COUNTERS["fallbacks"]+=1
            if os.getenv("MOCK_MODE","true").lower()!="true" and os.getenv("GNANI_API_KEY"):
                for chunk in result.get("chunks",[]):
                    t=time.perf_counter()
                    try:
                        audio=await gnani_tts.synthesize(chunk,result.get("language","hi"))
                        METRICS["tts_ms"].append((time.perf_counter()-t)*1000)
                        if audio: await ws.send_json({"type":"audio","audio":base64.b64encode(audio).decode("ascii"),"mime":"audio/wav"})
                    except Exception as ex: logging.warning("Timbre fallback: %s",ex)
            await ws.send_json({"type":"response","result":result})
    except WebSocketDisconnect: pass

dist=Path(__file__).resolve().parent.parent/"frontend"/"dist"
if dist.exists():
    app.mount("/assets",StaticFiles(directory=dist/"assets"),name="assets")
    @app.get("/{path:path}")
    async def frontend(path:str): return FileResponse(dist/"index.html")
