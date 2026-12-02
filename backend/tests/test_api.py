"""接口冒烟测试：覆盖登录、设备、能耗、告警与优化建议。"""
import os
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

TEST_DB = BACKEND / "data" / "test_app.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    if TEST_DB.exists():
        TEST_DB.unlink()
    with TestClient(app) as c:
        yield c
    from app.db.session import engine
    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


@pytest.fixture(scope="session")
def token(client):
    res = client.post("/api/auth/login", json={"username": "demo", "password": "demo123"})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.fixture(scope="session")
def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def home_id(client, auth):
    homes = client.get("/api/homes", headers=auth).json()
    assert homes
    return homes[0]["id"]


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_requires_auth(client):
    assert client.get("/api/homes").status_code == 401


def test_device_list(client, auth, home_id):
    res = client.get(f"/api/homes/{home_id}/devices", headers=auth)
    assert res.status_code == 200
    devices = res.json()
    assert len(devices) == 10
    assert {d["type"] for d in devices} >= {"ac", "light", "fridge"}


def test_toggle_device(client, auth, home_id):
    devices = client.get(f"/api/homes/{home_id}/devices?type=light", headers=auth).json()
    target = devices[0]
    res = client.post(
        f"/api/devices/{target['id']}/toggle", json={"is_on": True}, headers=auth
    )
    assert res.status_code == 200
    assert res.json()["is_on"] is True


def test_toggle_offline_device_rejected(client, auth, home_id):
    devices = client.get(f"/api/homes/{home_id}/devices", headers=auth).json()
    offline = next(d for d in devices if not d["is_online"])
    res = client.post(
        f"/api/devices/{offline['id']}/toggle", json={"is_on": True}, headers=auth
    )
    assert res.status_code == 400
    assert "离线" in res.json()["detail"]


def test_telemetry(client, auth, home_id):
    devices = client.get(f"/api/homes/{home_id}/devices", headers=auth).json()
    res = client.get(f"/api/devices/{devices[0]['id']}/telemetry?hours=24", headers=auth)
    assert res.status_code == 200
    points = res.json()
    assert points and points[0]["power_w"] >= 0


def test_dashboard(client, auth, home_id):
    data = client.get(f"/api/homes/{home_id}/dashboard", headers=auth).json()
    assert data["total_devices"] == 10
    assert data["week_kwh"] > 0
    assert len(data["hourly_power"]) == 24


def test_energy_summary(client, auth, home_id):
    data = client.get(f"/api/homes/{home_id}/energy/summary?days=7", headers=auth).json()
    assert data["total_kwh"] > 0
    assert data["total_cost"] > 0
    assert data["peak_hour_kwh"] > 0
    assert len(data["by_device"]) == 10
    assert len(data["daily"]) == 7
    # 各设备电量之和应等于总量（允许四舍五入误差）
    assert abs(sum(d["energy_kwh"] for d in data["by_device"]) - data["total_kwh"]) < 0.05


def test_generate_optimizations(client, auth, home_id):
    res = client.post(f"/api/homes/{home_id}/optimizations/generate", headers=auth)
    assert res.status_code == 200
    items = res.json()
    assert len(items) > 0
    assert all(item["estimated_saving_cost"] >= 0 for item in items)


def test_accept_optimization(client, auth, home_id):
    items = client.get(f"/api/homes/{home_id}/optimizations", headers=auth).json()
    target = items[0]
    res = client.patch(f"/api/optimizations/{target['id']}?status=applied", headers=auth)
    assert res.status_code == 200
    assert res.json()["status"] == "applied"


def test_alerts_and_scan(client, auth, home_id):
    alerts = client.get(f"/api/homes/{home_id}/alerts", headers=auth).json()
    assert isinstance(alerts, list)
    res = client.post(f"/api/homes/{home_id}/alerts/scan", headers=auth)
    assert res.status_code == 200
    assert "created" in res.json()


def test_alert_resolve(client, auth, home_id):
    alerts = client.get(f"/api/homes/{home_id}/alerts?resolved=false", headers=auth).json()
    if not alerts:
        pytest.skip("没有未处理告警")
    res = client.post(f"/api/alerts/{alerts[0]['id']}/resolve", headers=auth)
    assert res.status_code == 200
