import re, unicodedata
from .service_lookup import all_services

def normalize(text: str) -> str:
    text=unicodedata.normalize("NFKC",text).casefold()
    return re.sub(r"[^\w\s]+"," ",text).strip()

def match_intent(text: str) -> dict:
    q=normalize(text)
    scored=[]
    for service in all_services():
        terms=[service["id"],*service["aliases"],*service["name"].values()]
        score=max((len(normalize(t)) for t in terms if normalize(t) and normalize(t) in q),default=0)
        if score: scored.append((score,service["id"]))
    scored.sort(reverse=True)
    if not scored: return {"service_id":None,"confidence":0.0}
    score,sid=scored[0]
    confidence=min(.99,.55+score/45)
    if len(scored)>1 and scored[0][0]==scored[1][0]: confidence=.52
    return {"service_id":sid,"confidence":round(confidence,2)}
