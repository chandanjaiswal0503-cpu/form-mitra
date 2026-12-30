from fastapi.testclient import TestClient
from backend.main import app

def test_health_services_and_phone_stub():
    client=TestClient(app)
    assert client.get('/health').json()['ok'] is True
    assert len(client.get('/api/services').json())==8
    response=client.post('/telephony/twilio',json={'CallSid':'demo'})
    assert response.status_code==200 and response.json()['mock'] is True

def test_websocket_text_conversation():
    client=TestClient(app)
    with client.websocket_connect('/ws/voice') as ws:
        ws.send_json({'text':'mujhe income certificate chahiye','language':'hi'})
        result=ws.receive_json()['result']
        assert result['kind']=='question'
        assert result['service_id']=='income_certificate'
