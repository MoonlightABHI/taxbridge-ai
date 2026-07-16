from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("DATABASE_URL", f"sqlite:///{ROOT / 'test_taxbridge.db'}")
os.environ.setdefault("APP_SECRET_KEY", "test-secret-key")
os.environ.setdefault("DATA_DIR", str(ROOT / "test_data"))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def test_health_endpoint():
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["ok"] is True


def test_register_login_dashboard_flow():
    email = f"smoke-{uuid4().hex[:8]}@example.com"
    with TestClient(app) as client:
        response = client.post("/register", data={"firm_name": "Smoke CA", "email": email, "password": "smoke12345"}, follow_redirects=False)
        assert response.status_code == 303
        dashboard = client.get("/app")
        assert dashboard.status_code == 200
        assert "CA reconciliation dashboard" in dashboard.text
