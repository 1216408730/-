"""能耗统计与费用计算。"""
from collections import defaultdict
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timeutil import now_local
from app.models import Device, Room, Telemetry
from app.schemas import (
    DailyEnergy,
    DeviceEnergy,
    EnergySummary,
    RoomEnergy,
)

DEFAULT_TARIFFS = [
    {"name": "谷时", "start_hour": 23, "end_hour": 8, "price_per_kwh": 0.35, "color": "#43A047"},
    {"name": "平时", "start_hour": 8, "end_hour": 18, "price_per_kwh": 0.65, "color": "#1E88E5"},
    {"name": "峰时", "start_hour": 18, "end_hour": 22, "price_per_kwh": 1.05, "color": "#E53935"},
    {"name": "平时", "start_hour": 22, "end_hour": 23, "price_per_kwh": 0.65, "color": "#1E88E5"},
]


def tariff_for_hour(hour: int) -> dict:
    for item in DEFAULT_TARIFFS:
        start, end = item["start_hour"], item["end_hour"]
        if start < end:
            if start <= hour < end:
                return item
        else:  # 跨零点
            if hour >= start or hour < end:
                return item
    return DEFAULT_TARIFFS[1]


def price_at(dt: datetime) -> float:
    return tariff_for_hour(dt.hour)["price_per_kwh"]


def _rows(db: Session, home_id: int, start: datetime):
    stmt = (
        select(Telemetry, Device)
        .join(Device, Telemetry.device_id == Device.id)
        .where(Device.home_id == home_id, Telemetry.ts >= start)
    )
    return db.execute(stmt).all()


def summarize(db: Session, home_id: int, days: int = 7) -> EnergySummary:
    now = now_local()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    start = today - timedelta(days=max(0, days - 1))
    rows = _rows(db, home_id, start)

    total_kwh = 0.0
    total_cost = 0.0
    peak_kwh = 0.0
    valley_kwh = 0.0
    per_device: dict[int, dict] = {}
    per_room: dict[int | None, float] = defaultdict(float)
    per_day: dict[str, float] = defaultdict(float)
    per_day_cost: dict[str, float] = defaultdict(float)
    hourly_power = [0.0] * 24
    hourly_count = [0] * 24

    rooms = {r.id: r for r in db.scalars(select(Room).where(Room.home_id == home_id))}
    devices = {d.id: d for d in db.scalars(select(Device).where(Device.home_id == home_id))}

    for telemetry, device in rows:
        kwh = telemetry.energy_kwh
        price = price_at(telemetry.ts)
        cost = kwh * price
        total_kwh += kwh
        total_cost += cost
        day = telemetry.ts.strftime("%Y-%m-%d")
        per_day[day] += kwh
        per_day_cost[day] += cost
        hour = telemetry.ts.hour
        if 18 <= hour < 22:
            peak_kwh += kwh
        if hour >= 23 or hour < 8:
            valley_kwh += kwh
        item = per_device.setdefault(
            device.id,
            {"name": device.name, "type": device.type, "kwh": 0.0, "cost": 0.0},
        )
        item["kwh"] += kwh
        item["cost"] += cost
        per_room[device.room_id] += kwh
        hourly_power[hour] += telemetry.power_w
        hourly_count[hour] += 1

    by_device = sorted(
        [
            DeviceEnergy(
                device_id=did,
                name=info["name"],
                type=info["type"],
                energy_kwh=round(info["kwh"], 3),
                cost=round(info["cost"], 2),
                share=round(info["kwh"] / total_kwh * 100, 1) if total_kwh else 0.0,
            )
            for did, info in per_device.items()
        ],
        key=lambda x: x.energy_kwh,
        reverse=True,
    )

    by_room = [
        RoomEnergy(
            room_id=rid,
            name=rooms[rid].name if rid in rooms else "未分配",
            energy_kwh=round(kwh, 3),
            cost=round(sum(
                i["cost"] for did, i in per_device.items()
                if devices.get(did) and devices[did].room_id == rid
            ), 2),
        )
        for rid, kwh in sorted(per_room.items(), key=lambda x: x[1], reverse=True)
    ]

    daily = [
        DailyEnergy(
            date=day,
            energy_kwh=round(per_day[day], 3),
            cost=round(per_day_cost[day], 2),
        )
        for day in sorted(per_day)
    ]

    hourly = [
        round(hourly_power[h] / hourly_count[h], 1) if hourly_count[h] else 0.0
        for h in range(24)
    ]

    return EnergySummary(
        home_id=home_id,
        days=days,
        total_kwh=round(total_kwh, 3),
        total_cost=round(total_cost, 2),
        avg_daily_kwh=round(total_kwh / days, 3),
        peak_hour_kwh=round(peak_kwh, 3),
        valley_hour_kwh=round(valley_kwh, 3),
        by_device=by_device,
        by_room=by_room,
        daily=daily,
        hourly=hourly,
    )


def today_stats(db: Session, home_id: int) -> tuple[float, float]:
    start = now_local().replace(hour=0, minute=0, second=0, microsecond=0)
    rows = _rows(db, home_id, start)
    kwh = sum(t.energy_kwh for t, _ in rows)
    cost = sum(t.energy_kwh * price_at(t.ts) for t, _ in rows)
    return round(kwh, 3), round(cost, 2)


def window_stats(db: Session, home_id: int, hours: int) -> tuple[float, float]:
    start = now_local() - timedelta(hours=hours)
    rows = _rows(db, home_id, start)
    kwh = sum(t.energy_kwh for t, _ in rows)
    cost = sum(t.energy_kwh * price_at(t.ts) for t, _ in rows)
    return round(kwh, 3), round(cost, 2)
    # 负责人：张钊洋（能耗统计与电费）

