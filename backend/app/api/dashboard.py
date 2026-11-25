"""首页仪表盘聚合接口。"""
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_home_or_404
from app.db.session import get_db
from app.models import Alert, Device, Optimization, User
from app.schemas import Dashboard
from app.services.energy import summarize, today_stats

router = APIRouter(prefix="/api", tags=["仪表盘"])


@router.get("/homes/{home_id}/dashboard", response_model=Dashboard, summary="首页数据")
def dashboard(home_id: int, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    home = get_home_or_404(db, user, home_id)

    today_kwh, today_cost = today_stats(db, home.id)

    # 与「能耗分析」页保持同一口径：按自然日统计
    week_summary = summarize(db, home.id, 7)
    month_summary = summarize(db, home.id, 30)
    week_kwh, week_cost = week_summary.total_kwh, week_summary.total_cost
    month_kwh, month_cost = month_summary.total_kwh, month_summary.total_cost

    total_devices = db.scalar(
        select(func.count()).select_from(Device).where(Device.home_id == home.id)
    ) or 0
    online_devices = db.scalar(
        select(func.count()).select_from(Device).where(
            Device.home_id == home.id, Device.is_online.is_(True)
        )
    ) or 0
    active_devices = db.scalar(
        select(func.count()).select_from(Device).where(
            Device.home_id == home.id, Device.is_on.is_(True)
        )
    ) or 0
    open_alerts = db.scalar(
        select(func.count()).select_from(Alert).where(
            Alert.home_id == home.id, Alert.resolved.is_(False)
        )
    ) or 0
    suggestions = db.scalar(
        select(func.count()).select_from(Optimization).where(
            Optimization.home_id == home.id, Optimization.status == "new"
        )
    ) or 0
    potential = db.scalar(
        select(func.coalesce(func.sum(Optimization.estimated_saving_cost), 0.0)).where(
            Optimization.home_id == home.id, Optimization.status == "new"
        )
    ) or 0.0

    return Dashboard(
        home_id=home.id,
        today_kwh=today_kwh,
        today_cost=today_cost,
        week_kwh=week_kwh,
        week_cost=week_cost,
        month_kwh=month_kwh,
        month_cost=month_cost,
        online_devices=int(online_devices),
        total_devices=int(total_devices),
        active_devices=int(active_devices),
        open_alerts=int(open_alerts),
        suggestions=int(suggestions),
        potential_saving_cost=round(float(potential), 2),
        hourly_power=week_summary.hourly,
        device_ranking=week_summary.by_device[:5],
    )

