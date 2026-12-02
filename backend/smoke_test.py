# -*- coding: utf-8 -*-
"""端到端冒烟测试：登录、设备、能耗、优化建议。"""
import json
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


login = call("/api/auth/login", "POST", {"username": "demo", "password": "demo123"})
token = login["access_token"]
print("login ok, user =", login["user"]["display_name"])

homes = call("/api/homes", token=token)
print("homes:", [(h["id"], h["name"]) for h in homes])
hid = homes[0]["id"]

devices = call(f"/api/homes/{hid}/devices", token=token)
print("devices:", len(devices))
for d in devices[:4]:
    print(f"  {d['id']} {d['name']:<8} {d['type']:<12} {d['rated_power_w']:>5.0f}W online={d['is_online']}")

dash = call(f"/api/homes/{hid}/dashboard", token=token)
print(f"dashboard: today={dash['today_kwh']}kWh/¥{dash['today_cost']} "
      f"week={dash['week_kwh']}kWh devices={dash['online_devices']}/{dash['total_devices']} "
      f"alerts={dash['open_alerts']}")

summary = call(f"/api/homes/{hid}/energy/summary?days=7", token=token)
print(f"energy: total={summary['total_kwh']}kWh cost=¥{summary['total_cost']} "
      f"peak={summary['peak_hour_kwh']} valley={summary['valley_hour_kwh']}")
print("top3:")
for item in summary["by_device"][:3]:
    print(f"  {item['name']:<8} {item['energy_kwh']:>7.2f}kWh {item['share']:>5.1f}%")

opts = call(f"/api/homes/{hid}/optimizations/generate", "POST", token=token)
print("optimizations:", len(opts))
for o in opts[:3]:
    print(f"  [{o['type']}] {o['title']}  预计省 ¥{o['estimated_saving_cost']}")

alerts = call(f"/api/homes/{hid}/alerts", token=token)
print("alerts:", [(a["type"], a["device_name"], a["severity"]) for a in alerts])

scan = call(f"/api/homes/{hid}/alerts/scan", "POST", token=token)
print("anomaly scan:", scan)
