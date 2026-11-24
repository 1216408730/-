"""能耗统计接口。"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timeutil import now_local
from app.api.deps import get_current_user, get_home_or_404
from app.db.session import get_db
from app.models import Device, Telemetry, User
from app.schemas import EnergySummary, TariffOut
from app.services.energy import DEFAULT_TARIFFS, summarize

router = APIRouter(prefix="/api", tags=["能耗"])


@router.get("/homes/{home_id}/energy/summary", response_model=EnergySummary,
            summary="能耗汇总（按设备/房间/日/时段）")
def energy_summary(
    home_id: int,
    days: int = Query(default=7, ge=1, le=90),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    home = get_home_or_404(db, user, home_id)
    return summarize(db, home.id, days)


@router.get("/homes/{home_id}/energy/timeseries", summary="功率时序（按采样点聚合）")
def energy_timeseries(
    home_id: int,
    hours: int = Query(default=24, ge=1, le=24 * 7),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    home = get_home_or_404(db, user, home_id)
    start = now_local() - timedelta(hours=hours)
    rows = db.execute(
        select(Telemetry.ts, Telemetry.power_w, Telemetry.energy_kwh)
        .join(Device, Device.id == Telemetry.device_id)
        .where(Device.home_id == home.id, Telemetry.ts >= start)
        .order_by(Telemetry.ts)
    ).all()

    buckets: dict[datetime, list[float]] = {}
    for ts, power, energy in rows:
        bucket = buckets.setdefault(ts, [0.0, 0.0])
        bucket[0] += power
        bucket[1] += energy

    return [
        {"ts": ts.isoformat(timespec="minutes"), "power_w": round(p, 1), "energy_kwh": round(e, 4)}
        for ts, (p, e) in sorted(buckets.items())
    ]


@router.get("/tariffs", response_model=list[TariffOut], summary="分时电价")
def tariffs(db: Session = Depends(get_db)):
    from app.models import Tariff

    rows = list(db.scalars(select(Tariff).order_by(Tariff.start_hour)))
    if rows:
        return rows
    return [TariffOut(id=i, **item) for i, item in enumerate(DEFAULT_TARIFFS, 1)]
