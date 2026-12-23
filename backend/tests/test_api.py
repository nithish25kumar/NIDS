import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def test_login_required(client):
    assert client.get("/api/alerts").status_code == 401


def test_bad_password_rejected(client):
    r = client.post("/api/auth/login", data={"username": "admin", "password": "wrong"})
    assert r.status_code == 401


def test_login_and_read_stats(client, auth):
    stats = client.get("/api/stats", headers=auth).json()
    assert stats["monitoring_active"] is False
    assert set(stats) >= {"total_alerts", "critical", "warning", "ml_model_loaded"}


def test_replay_needs_existing_file(client, auth):
    r = client.post("/api/monitor/start", params={"mode": "replay", "csv_path": "/no/such.csv"},
                    headers=auth)
    assert r.status_code == 400


def test_websocket_rejects_without_token(client):
    import pytest
    from starlette.websockets import WebSocketDisconnect
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/alerts") as ws:
            ws.receive_text()
