"""FastAPI 入口。"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from app.api import alerts, auth, dashboard, devices, energy, homes, optimizations, simulate
from app.core.config import BASE_DIR, settings
from app.db.session import SessionLocal, init_db
from app.models import User
from app.services.seed import seed_demo, seed_tariffs


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with SessionLocal() as db:
        seed_tariffs(db)
        if db.scalar(select(User).limit(1)) is None:
            seed_demo(db)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="智能家居设备管理、能耗统计、异常告警与节能优化（课程项目原型）",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (auth, homes, devices, energy, alerts, optimizations, dashboard, simulate):
    app.include_router(module.router)


@app.get("/api/health", tags=["系统"], summary="健康检查")
def health():
    return {"status": "ok", "app": settings.app_name, "version": settings.version}


@app.get("/api", include_in_schema=False)
def api_root():
    return JSONResponse({"docs": "/docs", "health": "/api/health"})


frontend_dir: Path = BASE_DIR.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
