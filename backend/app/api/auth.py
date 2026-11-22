"""认证接口。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models import Home, User
from app.schemas import Token, UserLogin, UserOut, UserRegister
from app.services.seed import seed_demo, seed_tariffs

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/register", response_model=Token, summary="注册并登录")
def register(payload: UserRegister, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.username == payload.username)):
        raise HTTPException(status_code=400, detail="用户名已存在")
    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name or payload.username,
    )
    db.add(user)
    db.flush()
    db.add(Home(owner_id=user.id, name="我的家", address="", area_m2=90))
    db.commit()
    db.refresh(user)
    token = create_access_token(str(user.id), {"role": user.role})
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=Token, summary="登录")
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == payload.username))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    token = create_access_token(str(user.id), {"role": user.role})
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut, summary="当前用户")
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/demo-data", summary="写入演示数据（幂等）")
def demo_data(db: Session = Depends(get_db)):
    seed_tariffs(db)
    user = seed_demo(db)
    return {"username": "demo", "password": "demo123", "user_id": user.id}
