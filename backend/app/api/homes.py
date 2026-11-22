"""家庭与房间接口。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_home_or_404
from app.db.session import get_db
from app.models import Home, Room, User
from app.schemas import HomeCreate, HomeOut, RoomCreate, RoomOut

router = APIRouter(prefix="/api", tags=["家庭"])


@router.get("/homes", response_model=list[HomeOut], summary="家庭列表")
def list_homes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(Home).where(Home.owner_id == user.id).order_by(Home.id)))


@router.post("/homes", response_model=HomeOut, summary="创建家庭")
def create_home(payload: HomeCreate, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    home = Home(owner_id=user.id, **payload.model_dump())
    db.add(home)
    db.commit()
    db.refresh(home)
    return home


@router.get("/homes/{home_id}", summary="家庭详情（含房间）")
def get_home(home_id: int, user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    home = get_home_or_404(db, user, home_id)
    rooms = list(db.scalars(select(Room).where(Room.home_id == home.id).order_by(Room.id)))
    return {
        "home": HomeOut.model_validate(home),
        "rooms": [RoomOut.model_validate(r) for r in rooms],
    }


@router.get("/homes/{home_id}/rooms", response_model=list[RoomOut], summary="房间列表")
def list_rooms(home_id: int, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    home = get_home_or_404(db, user, home_id)
    return list(db.scalars(select(Room).where(Room.home_id == home.id).order_by(Room.id)))


@router.post("/homes/{home_id}/rooms", response_model=RoomOut, summary="新增房间")
def create_room(home_id: int, payload: RoomCreate, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    home = get_home_or_404(db, user, home_id)
    exists = db.scalar(
        select(Room).where(Room.home_id == home.id, Room.name == payload.name)
    )
    if exists:
        raise HTTPException(status_code=400, detail="房间名已存在")
    room = Room(home_id=home.id, **payload.model_dump())
    db.add(room)
    db.commit()
    db.refresh(room)
    return room
