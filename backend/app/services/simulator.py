"""设备功耗模型与数据模拟。

真实系统里遥测来自智能插座/电表；这里用「按设备类型 + 时段」的概率模型生成，
保证演示数据的曲线合理（空调午后高、照明夜间高、冰箱全天循环）。
"""
import math
import random
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timeutil import now_local
from app.models import Alert, Device, DeviceType, Telemetry


def _noise(rng: random.Random, scale: float = 0.08) -> float:
    return 1.0 + rng.uniform(-scale, scale)


def profile_power(device: Device, dt: datetime, rng: random.Random, auto: bool = True) -> float:
    """返回某时刻的瞬时功率（W）。auto=True 按类型自动作息，否则遵循 is_on。"""
    if not device.is_online:
        return 0.0
    if not auto:
        if not device.is_on:
            return max(0.0, device.standby_power_w * _noise(rng, 0.15))
        return max(5.0, device.rated_power_w * 0.75 * _noise(rng))

    hour = dt.hour + dt.minute / 60.0
    rated = device.rated_power_w or 100.0
    standby = device.standby_power_w or 0.0
    kind = device.type

    if kind == DeviceType.FRIDGE.value:
        duty = 0.42 if 10 <= hour <= 22 else 0.28
        if rng.random() < duty:
            return 95.0 * _noise(rng)
        return max(0.0, standby * _noise(rng))

    if kind == DeviceType.AC.value:
        if 11 <= hour <= 23:
            base = rated * (0.55 + 0.35 * math.sin((hour - 11) / 12 * math.pi))
            return base * _noise(rng, 0.12)
        return max(0.0, standby * _noise(rng))

    if kind == DeviceType.LIGHT.value:
        if hour >= 18 or hour < 1 or 6 <= hour < 8:
            return max(8.0, rated * 0.6 * _noise(rng, 0.1))
        return max(0.0, standby * _noise(rng))

    if kind == DeviceType.WATER_HEATER.value:
        if 20 <= hour <= 23 or 6.5 <= hour <= 7.5:
            return rated * 0.85 * _noise(rng, 0.1)
        return max(0.0, standby * _noise(rng))

    if kind == DeviceType.TV.value:
        if 19 <= hour <= 23:
            return max(30.0, rated * 0.7 * _noise(rng, 0.15))
        return max(0.0, standby * _noise(rng))

    if kind == DeviceType.WASHER.value:
        if 9 <= hour <= 11 and rng.random() < 0.5:
            return rated * 0.8 * _noise(rng)
        return max(0.0, standby * _noise(rng))

    if kind == DeviceType.SOCKET.value:
        if rng.random() < 0.12:
            return max(20.0, rated * 0.5 * _noise(rng))
        return max(0.0, standby * _noise(rng))

    if device.is_on:
        return max(10.0, rated * 0.6 * _noise(rng))
    return max(0.0, standby * _noise(rng))


def simulate(
    db: Session,
    home_id: int,
    minutes: int = 5,
    steps: int = 12,
    end: datetime | None = None,
    auto: bool = False,
    check_alerts: bool = True,
    seed: int | None = None,
) -> int:
    """生成 steps 个采样点，覆盖 [end - steps*minutes, end]。返回写入行数。"""
    rng = random.Random(seed)
    end = end or now_local()
    end = end.replace(second=0, microsecond=0)
    devices = list(db.scalars(select(Device).where(Device.home_id == home_id)))
    if not devices:
        return 0

    rows: list[Telemetry] = []
    start = end - timedelta(minutes=minutes * (steps - 1))
    for i in range(steps):
        ts = start + timedelta(minutes=minutes * i)
        for device in devices:
            power = profile_power(device, ts, rng, auto=auto)
            energy = power * (minutes / 60.0) / 1000.0
            rows.append(
                Telemetry(
                    device_id=device.id,
                    ts=ts,
                    power_w=round(power, 1),
                    energy_kwh=round(energy, 5),
                    voltage=round(220 + rng.uniform(-3, 3), 1),
                    current_a=round(power / 220.0, 3),
                )
            )

    db.add_all(rows)
    db.commit()

    if check_alerts:
        _check_overload(db, home_id, devices, rng)
    return len(rows)


def _check_overload(db: Session, home_id: int, devices: list[Device], rng: random.Random) -> None:
    recent = now_local() - timedelta(minutes=30)
    open_alerts = {
        a.device_id
        for a in db.scalars(
            select(Alert).where(
                Alert.home_id == home_id,
                Alert.type == "overload",
                Alert.resolved.is_(False),
                Alert.created_at >= recent,
            )
        )
    }
    for device in devices:
        if not device.is_online or device.rated_power_w <= 0:
            continue
        last = db.scalars(
            select(Telemetry)
            .where(Telemetry.device_id == device.id)
            .order_by(Telemetry.ts.desc())
            .limit(1)
        ).first()
        if last is None:
            continue
        if last.power_w > device.rated_power_w * 1.15 and device.id not in open_alerts:
            db.add(
                Alert(
                    home_id=home_id,
                    device_id=device.id,
                    type="overload",
                    severity="critical",
                    message=f"{device.name} 功率 {last.power_w:.0f} W，超过额定 {device.rated_power_w:.0f} W",
                    value=round(last.power_w, 1),
                )
            )
        if not device.is_online and device.id not in open_alerts:
            db.add(
                Alert(
                    home_id=home_id,
                    device_id=device.id,
                    type="offline",
                    severity="warning",
                    message=f"{device.name} 已离线",
                    value=0.0,
                )
            )
    db.commit()
