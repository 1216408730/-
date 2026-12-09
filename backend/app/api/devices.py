"""设备管理与遥测接口。"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timeutil import now_local
from app.api.deps import get_current_user, get_home_or_404
from app.db.session import get_db
from app.models import Device, Room, Telemetry, User
from app.schemas import (
    DeviceCreate,
    DeviceOut,
    DeviceToggle,
    DeviceUpdate,
    TelemetryPoint,
)

router = APIRouter(prefix="/api", tags=["设备"])


def _device_or_404(db: Session, user: User, device_id: int) -> Device:
    device = db.get(Device, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="设备不存在")
    home = db.get(Device, device_id).home
    if home.owner_id != user.id:
        raise HTTPException(status_code=404, detail="设备不存在")
    return device


@router.get("/homes/{home_id}/devices", response_model=list[DeviceOut], summary="设备列表")
def list_devices(
    home_id: int,
    room_id: int | None = None,
    type: str | None = None,
    online: bool | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    home = get_home_or_404(db, user, home_id)
    stmt = select(Device).where(Device.home_id == home.id)
    if room_id is not None:
        stmt = stmt.where(Device.room_id == room_id)
    if type:
        stmt = stmt.where(Device.type == type)
    if online is not None:
        stmt = stmt.where(Device.is_online.is_(online))
    return list(db.scalars(stmt.order_by(Device.id)))


@router.post("/homes/{home_id}/devices", response_model=DeviceOut, summary="新增设备")
def create_device(home_id: int, payload: DeviceCreate, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    home = get_home_or_404(db, user, home_id)
    if payload.room_id is not None:
        room = db.get(Room, payload.room_id)
        if room is None or room.home_id != home.id:
            raise HTTPException(status_code=400, detail="房间不属于该家庭")
    device = Device(home_id=home.id, **payload.model_dump())
    db.add(device)
    db.commit()
    db.refresh(device)
    return device


@router.get("/devices/{device_id}", response_model=DeviceOut, summary="设备详情")
def get_device(device_id: int, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    return _device_or_404(db, user, device_id)


@router.patch("/devices/{device_id}", response_model=DeviceOut, summary="修改设备")
def update_device(device_id: int, payload: DeviceUpdate, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    device = _device_or_404(db, user, device_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(device, key, value)
    db.commit()
    db.refresh(device)
    return device


@router.delete("/devices/{device_id}", summary="删除设备")
def delete_device(device_id: int, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    device = _device_or_404(db, user, device_id)
    db.delete(device)
    db.commit()
    return {"ok": True}


@router.post("/devices/{device_id}/toggle", response_model=DeviceOut, summary="开关设备")
def toggle_device(device_id: int, payload: DeviceToggle, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    device = _device_or_404(db, user, device_id)
    if not device.is_online:
        raise HTTPException(status_code=400, detail="设备离线，无法控制")
    if not device.controllable:
        raise HTTPException(status_code=400, detail="该设备不支持远程控制")
    device.is_on = payload.is_on
    db.commit()
    db.refresh(device)
    return device


@router.get("/devices/{device_id}/telemetry", response_model=list[TelemetryPoint],
            summary="设备遥测")
def device_telemetry(
    device_id: int,
    hours: int = Query(default=24, ge=1, le=24 * 30),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    device = _device_or_404(db, user, device_id)
    start = now_local() - timedelta(hours=hours)
    rows = db.scalars(
        select(Telemetry)
        .where(Telemetry.device_id == device.id, Telemetry.ts >= start)
        .order_by(Telemetry.ts)
    )
    return [
        TelemetryPoint(ts=r.ts, power_w=r.power_w, energy_kwh=r.energy_kwh) for r in rows
    ]
python




# 负责人：胡文阔（家庭与设备管理模块）
