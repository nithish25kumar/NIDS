import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("IDS_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("IDS_SECRET_KEY", "test-secret")
    import importlib

    from fastapi.testclient import TestClient

    import config
    import db.database as database
    importlib.reload(config)
    importlib.reload(database)
    import main
    importlib.reload(main)
    return TestClient(main.app)


@pytest.fixture()
def auth(client):
    token = client.post("/api/auth/login",
                        data={"username": "admin", "password": "changeme123"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
