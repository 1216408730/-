"""通用依赖：鉴权与资源归属校验。"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.session import get_db
from app.models import Home, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="登录已失效，请重新登录",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_error
    try:
        payload = decode_token(token)
    except Exception:
        raise credentials_error
    user_id = payload.get("sub")
    user = db.get(User, int(user_id)) if user_id else None
    if user is None:
        raise credentials_error
    return user


def get_home_or_404(db: Session, user: User, home_id: int) -> Home:
    home = db.get(Home, home_id)
    if home is None or home.owner_id != user.id:
        raise HTTPException(status_code=404, detail="家庭不存在")
    return home


def first_home(db: Session, user: User) -> Home:
    home = db.scalar(select(Home).where(Home.owner_id == user.id).order_by(Home.id))
    if home is None:
        raise HTTPException(status_code=400, detail="请先创建一个家庭")
    return home
