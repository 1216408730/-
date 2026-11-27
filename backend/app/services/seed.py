"""演示数据初始化。"""
import random
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timeutil import now_local
from app.core.security import hash_password
from app.models import (
    Alert,
    Device,
    DeviceType,
    Home,
    Room,
    Tariff,
    Telemetry,
    User,
)
from app.services.energy import DEFAULT_TARIFFS

DEMO_USERNAME = "demo"
DEMO_PASSWORD = "demo123"

ROOMS = [
    ("客厅", 1),
    ("主卧", 1),
    ("次卧", 1),
    ("厨房", 1),
    ("卫生间", 1),
    ("书房", 1),
]

# name, type, room, rated_w, standby_w, controllable, online
DEVICES = [
    ("客厅空调", DeviceType.AC.value, "客厅", 2200, 3.0, True, True),
    ("主卧空调", DeviceType.AC.value, "主卧", 1500, 2.0, True, True),
    ("客厅主灯", DeviceType.LIGHT.value, "客厅", 80, 0.5, True, True),
    ("餐厅吊灯", DeviceType.LIGHT.value, "客厅", 60, 0.3, True, True),
    ("冰箱", DeviceType.FRIDGE.value, "厨房", 150, 0.0, False, True),
    ("电热水器", DeviceType.WATER_HEATER.value, "卫生间", 2000, 1.5, True, True),
    ("客厅电视", DeviceType.TV.value, "客厅", 120, 8.0, True, True),
    ("洗衣机", DeviceType.WASHER.value, "卫生间", 500, 1.0, True, True),
    ("书房插座", DeviceType.SOCKET.value, "书房", 300, 1.0, True, True),
    ("次卧空调", DeviceType.AC.value, "次卧", 1200, 2.0, True, False),
]


def seed_tariffs(db: Session) -> None:
    if db.scalar(select(Tariff).limit(1)):
        return
    for item in DEFAULT_TARIFFS:
        db.add(Tariff(**item))
    db.commit()


def seed_demo(db: Session, history_days: int = 7, step_minutes: int = 5) -> User:
    existing = db.scalar(select(User).where(User.username == DEMO_USERNAME))
    if existing:
        return existing

    user = User(
        username=DEMO_USERNAME,
        password_hash=hash_password(DEMO_PASSWORD),
        display_name="演示用户",
        role="admin",
    )
    db.add(user)
    db.flush()

    home = Home(owner_id=user.id, name="我的家", address="杭州市西湖区", area_m2=118)
    db.add(home)
    db.flush()

    room_map: dict[str, Room] = {}
    for name, floor in ROOMS:
        room = Room(home_id=home.id, name=name, floor=floor)
        db.add(room)
        room_map[name] = room
    db.flush()

    devices: list[Device] = []
    for name, dtype, room_name, rated, standby, controllable, online in DEVICES:
        device = Device(
            home_id=home.id,
            room_id=room_map[room_name].id,
            name=name,
            type=dtype,
            brand="Demo",
            rated_power_w=rated,
            standby_power_w=standby,
            controllable=controllable,
            is_online=online,
            is_on=False,
            schedule_enabled=False,
        )
        db.add(device)
        devices.append(device)
    db.flush()

    # 生成历史遥测（按类型自动作息）
    from app.services.simulator import profile_power

    rng = random.Random(2026)
    end = now_local().replace(second=0, microsecond=0)
    steps = int(history_days * 24 * 60 / step_minutes)
    start = end - timedelta(minutes=step_minutes * (steps - 1))
    rows = []
    for i in range(steps):
        ts = start + timedelta(minutes=step_minutes * i)
        for device in devices:
            power = profile_power(device, ts, rng, auto=True)
            rows.append(
                {
                    "device_id": device.id,
                    "ts": ts,
                    "power_w": round(power, 1),
                    "energy_kwh": round(power * step_minutes / 60 / 1000, 5),
                    "voltage": round(220 + rng.uniform(-3, 3), 1),
                    "current_a": round(power / 220.0, 3),
                }
            )
    db.bulk_insert_mappings(Telemetry, rows)

    # 主动制造两条演示告警
    offline = next(d for d in devices if not d.is_online)
    db.add(
        Alert(
            home_id=home.id,
            device_id=offline.id,
            type="offline",
            severity="warning",
            message=f"{offline.name} 已离线超过 2 小时",
            value=0.0,
        )
    )
    db.add(
        Alert(
            home_id=home.id,
            device_id=devices[0].id,
            type="overload",
            severity="critical",
            message=f"{devices[0].name} 瞬时功率 2680 W，超过额定 2200 W",
            value=2680,
        )
    )
    db.commit()
    return user
