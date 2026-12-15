from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "rules"
    assert data["version"]
    assert data["stu_id"] == "230228"
    assert data["stu_variant"] == "10"


def test_health():
    assert client.get("/health/live").status_code == 200
    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"


def test_rules_list():
    response = client.get("/rules")
    assert response.status_code == 200
    assert response.json()["count"] == 1


def test_evaluate_below_threshold():
    response = client.post(
        "/rules/evaluate",
        json={"device_id": "dev-42", "temperature": 60.0},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["alert"] is False
    assert data["device_id"] == "dev-42"


def test_evaluate_above_threshold():
    response = client.post(
        "/rules/evaluate",
        json={"device_id": "dev-42", "temperature": 60.1},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["alert"] is True
    assert data["rule"] == "high-temperature"
    assert "dev-42" in data["message"]
