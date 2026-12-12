from fastapi.testclient import TestClient

from meteostat_api import create_app


def test_health():
    with TestClient(create_app()) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
