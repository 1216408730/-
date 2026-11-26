"""告警接口。"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.timeutil import now_local
from app.api.deps import get_current_user, get_home_or_404
from app.db.session import get_db
from app.models import Alert, Device, Telemetry, User

router = APIRouter(prefix="/api", tags=["告警"])


@router.get("/homes/{home_id}/alerts", summary="告警列表")
def list_alerts(
    home_id: int,
    resolved: bool | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    home = get_home_or_404(db, user, home_id)
    stmt = select(Alert).where(Alert.home_id == home.id)
    if resolved is not None:
        stmt = stmt.where(Alert.resolved.is_(resolved))
    rows = list(db.scalars(stmt.order_by(Alert.created_at.desc()).limit(limit)))
    names = {d.id: d.name for d in db.scalars(select(Device).where(Device.home_id == home.id))}
    return [
        {
            "id": a.id,
            "device_id": a.device_id,
            "device_name": names.get(a.device_id, "-"),
            "type": a.type,
            "severity": a.severity,
            "message": a.message,
            "value": a.value,
            "resolved": a.resolved,
            "created_at": a.created_at.isoformat(timespec="minutes"),
        }
        for a in rows
    ]


@router.post("/alerts/{alert_id}/resolve", summary="处理告警")
def resolve_alert(alert_id: int, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="告警不存在")
    home = db.get(Device, alert.device_id).home if alert.device_id else None
    if home is None or home.owner_id != user.id:
        raise HTTPException(status_code=404, detail="告警不存在")
    alert.resolved = True
    db.commit()
    return {"ok": True}


@router.post("/homes/{home_id}/alerts/scan", summary="扫描异常用电")
def scan_anomaly(home_id: int, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    """对比「今天」与「近 7 天日均」，超过 1.6 倍则产生异常告警。"""
    home = get_home_or_404(db, user, home_id)
    now = now_local()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=7)

    devices = list(db.scalars(select(Device).where(Device.home_id == home.id)))
    created = 0
    for device in devices:
        today_kwh = db.scalar(
            select(func.coalesce(func.sum(Telemetry.energy_kwh), 0.0)).where(
                Telemetry.device_id == device.id, Telemetry.ts >= today_start
            )
        ) or 0.0
        week_kwh = db.scalar(
            select(func.coalesce(func.sum(Telemetry.energy_kwh), 0.0)).where(
                Telemetry.device_id == device.id,
                Telemetry.ts >= week_start,
                Telemetry.ts < today_start,
            )
        ) or 0.0
        avg_daily = week_kwh / 7.0
        if avg_daily <= 0.05 or today_kwh < 0.1:
            continue
        ratio = today_kwh / avg_daily
        if ratio >= 1.6:
            exists = db.scalar(
                select(Alert).where(
                    Alert.device_id == device.id,
                    Alert.type == "anomaly",
                    Alert.created_at >= today_start,
                    Alert.resolved.is_(False),
                )
            )
            if exists:
                continue
            db.add(
                Alert(
                    home_id=home.id,
                    device_id=device.id,
                    type="anomaly",
                    severity="warning",
                    message=(
                        f"{device.name} 今日用电 {today_kwh:.2f} kWh，"
                        f"是近 7 天日均的 {ratio:.1f} 倍，请检查是否有异常运行"
                    ),
                    value=round(today_kwh, 3),
                )
            )
            created += 1
    db.commit()
    return {"created": created}
