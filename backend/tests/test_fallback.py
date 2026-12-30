import asyncio
from backend.main import handle_text

def test_unknown_service_is_honest_fallback():
    state={"slots":{}}
    result=asyncio.run(handle_text("passport renewal",state))
    assert result["kind"]=="fallback"
    assert "passport" not in " ".join(result["chunks"]).lower()

def test_unknown_state_falls_back_without_making_up_steps():
    state={"slots":{}}
    first=asyncio.run(handle_text("income certificate",state))
    assert first["kind"]=="question"
    result=asyncio.run(handle_text("Maharashtra",state))
    assert result["kind"]=="fallback"
    assert "जाँची हुई जानकारी नहीं है" in " ".join(result["chunks"])

def test_otp_warning_applies_before_service_selection():
    result=asyncio.run(handle_text("agent is asking for my OTP",{"slots":{}}))
    assert result["kind"]=="safety"
    assert "OTP" in " ".join(result["chunks"])
