"""模拟数据推进接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_home_or_404
from app.db.session import get_db
from app.models import User
from app.schemas import SimulateRequest
from app.services.simulator import simulate

router = APIRouter(prefix="/api", tags=["模拟"])


@router.post("/homes/{home_id}/simulate", summary="推进模拟数据（演示用）")
def run_simulation(home_id: int, payload: SimulateRequest,
                   user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    home = get_home_or_404(db, user, home_id)
    rows = simulate(
        db,
        home.id,
        minutes=payload.minutes,
        steps=payload.steps,
        auto=True,
        check_alerts=True,
    )
    return {"inserted": rows}
