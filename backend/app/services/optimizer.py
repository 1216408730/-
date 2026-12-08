"""节能优化建议生成（规则引擎）。

四类规则阈值（经示例数据调参）：
- 峰谷转移：峰时占比 >= 25% 且峰时电量 >= 0.3 kWh
- 待机功耗：待机功率 >= 2 W
- 高耗能设备：空调/热水器/冰箱且占总用电 >= 20%
- 定时策略：可控、已开定时、周电量 >= 1 kWh
"""
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.timeutil import now_local
from app.models import Device, DeviceType, Optimization, Telemetry
from app.services.energy import price_at, summarize

PEAK_START, PEAK_END = 18, 22
VALLEY_PRICE = 0.35
PEAK_PRICE = 1.05


def _peak_energy_by_device(db: Session, home_id: int, days: int) -> dict[int, float]:
    start = now_local() - timedelta(days=days)
    rows = db.execute(
        select(Telemetry.device_id, Telemetry.ts, Telemetry.energy_kwh)
        .join(Device, Device.id == Telemetry.device_id)
        .where(Device.home_id == home_id, Telemetry.ts >= start)
    ).all()
    result: dict[int, float] = {}
    for device_id, ts, kwh in rows:
        if PEAK_START <= ts.hour < PEAK_END:
            result[device_id] = result.get(device_id, 0.0) + kwh
    return result


def generate(db: Session, home_id: int, days: int = 7) -> list[Optimization]:
    summary = summarize(db, home_id, days)
    devices = {d.id: d for d in db.scalars(select(Device).where(Device.home_id == home_id))}
    peak_by_device = _peak_energy_by_device(db, home_id, days)

    db.execute(
        delete(Optimization).where(
            Optimization.home_id == home_id, Optimization.status == "new"
        )
    )

    created: list[Optimization] = []
    total_kwh = summary.total_kwh or 1e-9

    for item in summary.by_device:
        device = devices.get(item.device_id)
        if device is None:
            continue
        peak_kwh = peak_by_device.get(device.id, 0.0)
        peak_share = peak_kwh / max(item.energy_kwh, 1e-9)

        # 规则 1：峰时占比高且可延时 —— 建议转移到谷时
        if device.controllable and peak_share >= 0.25 and peak_kwh >= 0.3:
            shift_kwh = peak_kwh * 0.5
            saving = shift_kwh * (PEAK_PRICE - VALLEY_PRICE)
            created.append(
                Optimization(
                    home_id=home_id,
                    device_id=device.id,
                    type="peak_shift",
                    title=f"将「{device.name}」的用电移出峰时",
                    description=(
                        f"近 {days} 天该设备峰时（{PEAK_START}:00-{PEAK_END}:00）用电 {peak_kwh:.2f} kWh，"
                        f"占其总量 {peak_share * 100:.0f}%。若将其一半移到谷时（23:00-8:00），"
                        f"每周约省 {saving:.2f} 元。"
                    ),
                    estimated_saving_kwh=round(shift_kwh, 3),
                    estimated_saving_cost=round(saving, 2),
                )
            )

        # 规则 2：待机功耗 —— 建议拔插头/智能插座断电
        if device.standby_power_w >= 2.0:
            weekly_kwh = device.standby_power_w * 24 * 7 / 1000.0
            created.append(
                Optimization(
                    home_id=home_id,
                    device_id=device.id,
                    type="standby",
                    title=f"减少「{device.name}」的待机功耗",
                    description=(
                        f"该设备待机功率约 {device.standby_power_w:.1f} W，全年待机约 "
                        f"{weekly_kwh * 52:.1f} kWh。建议使用带开关的智能插座，不用时彻底断电。"
                    ),
                    estimated_saving_kwh=round(weekly_kwh, 3),
                    estimated_saving_cost=round(weekly_kwh * 0.65, 2),
                )
            )

        # 规则 3：高耗能设备 —— 建议温度/模式调整
        if item.type in (DeviceType.AC.value, DeviceType.WATER_HEATER.value, DeviceType.FRIDGE.value) \
                and item.share >= 20:
            saving_kwh = item.energy_kwh * 0.08
            created.append(
                Optimization(
                    home_id=home_id,
                    device_id=device.id,
                    type="high_consumption",
                    title=f"优化「{device.name}」的运行参数",
                    description=(
                        f"该设备占家庭总用电 {item.share:.0f}%（{item.energy_kwh:.2f} kWh/{days} 天）。"
                        "空调每调高 1℃ 约省 7%-10%，热水器建议设定 55℃ 并开启定时。"
                    ),
                    estimated_saving_kwh=round(saving_kwh, 3),
                    estimated_saving_cost=round(saving_kwh * 0.65, 2),
                )
            )

    # 规则 4：可定时设备 —— 建议设置作息
    for device in devices.values():
        if not device.controllable or not device.schedule_enabled:
            continue
        item = next((x for x in summary.by_device if x.device_id == device.id), None)
        if item and item.energy_kwh >= 1.0:
            saving_kwh = item.energy_kwh * 0.05
            created.append(
                Optimization(
                    home_id=home_id,
                    device_id=device.id,
                    type="schedule",
                    title=f"为「{device.name}」设置定时任务",
                    description=(
                        "该设备已标记为可定时但尚未配置作息。按家庭成员作息设置开关时间，"
                        "避免空转，预计可减少约 5% 用电。"
                    ),
                    estimated_saving_kwh=round(saving_kwh, 3),
                    estimated_saving_cost=round(saving_kwh * 0.65, 2),
                )
            )

    created.sort(key=lambda x: x.estimated_saving_cost, reverse=True)
    db.add_all(created)
    db.commit()
    for row in created:
        db.refresh(row)
    return created
