"""优化建议接口。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_home_or_404
from app.db.session import get_db
from app.models import Optimization, User
from app.schemas import OptimizationOut
from app.services.optimizer import generate

router = APIRouter(prefix="/api", tags=["优化建议"])


@router.get("/homes/{home_id}/optimizations", response_model=list[OptimizationOut],
            summary="优化建议列表")
def list_optimizations(home_id: int, user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    home = get_home_or_404(db, user, home_id)
    return list(
        db.scalars(
            select(Optimization)
            .where(Optimization.home_id == home.id)
            .order_by(Optimization.estimated_saving_cost.desc(), Optimization.id.desc())
        )
    )


@router.post("/homes/{home_id}/optimizations/generate",
             response_model=list[OptimizationOut], summary="生成优化建议")
def generate_optimizations(home_id: int, user: User = Depends(get_current_user),
                           db: Session = Depends(get_db)):
    home = get_home_or_404(db, user, home_id)
    return generate(db, home.id)


@router.patch("/optimizations/{optimization_id}", response_model=OptimizationOut,
              summary="采纳/忽略建议")
def update_optimization(optimization_id: int, status: str,
                        user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    if status not in {"new", "applied", "dismissed"}:
        raise HTTPException(status_code=400, detail="非法状态")
    item = db.get(Optimization, optimization_id)
    if item is None:
        raise HTTPException(status_code=404, detail="建议不存在")
    item.status = status
    db.commit()
    db.refresh(item)
    return item
