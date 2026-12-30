import json
from pathlib import Path

DATA_FILE=Path(__file__).resolve().parent.parent / "data" / "services.json"
def all_services() -> list[dict]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))
def get_service(service_id: str) -> dict | None:
    return next((s for s in all_services() if s["id"]==service_id),None)
