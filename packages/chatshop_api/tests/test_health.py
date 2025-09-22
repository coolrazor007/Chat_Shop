from fastapi.testclient import TestClient
from chatshop.api.main import app

def test_health_endpoints():
    client = TestClient(app)
    for path in ("/v1/healthz", "/v1/livez", "/v1/readyz"):
        r = client.get(path)
        assert r.status_code == 200
        assert "status" in r.json()
