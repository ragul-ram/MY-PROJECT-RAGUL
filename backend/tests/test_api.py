from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_summary():
    response = client.get("/api/dashboard/summary")
    assert response.status_code == 200
    assert response.json()["simulation"] is True


def test_prediction_rejects_negative_distance():
    response = client.post("/api/ai/predict-risk", json={"train_distance_m": -1})
    assert response.status_code == 422


def test_prediction_returns_disclaimer():
    response = client.post("/api/ai/predict-risk", json={
        "train_detected": True,
        "train_distance_m": 100,
        "train_speed_kmph": 80,
        "vehicle_detected": True,
        "pedestrian_detected": True,
        "other_obstacle_detected": True,
        "obstacle_on_crossing": True,
        "barrier_status": "open",
        "warning_signal_status": "normal",
        "weather": "fog",
        "visibility_m": 100,
        "track_occupancy": "uncertain",
        "sensor_health": "degraded",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["risk_level"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
    assert "simulation" in body["disclaimer"].lower() or "academic" in body["disclaimer"].lower()


def test_crossings_are_seeded():
    response = client.get("/api/crossings")
    assert response.status_code == 200
    assert len(response.json()) >= 4


def test_detection_status_is_explicit_about_model_and_camera():
    response = client.get("/api/detection/status")
    assert response.status_code == 200
    body = response.json()
    assert "no model weights" in body["status"]
    assert "browser camera" in body["camera_status"]
