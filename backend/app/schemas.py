"""Pydantic 模型。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- 认证 ----------
class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=64)
    display_name: str = Field(default="", max_length=50)


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserOut(ORMModel):
    id: int
    username: str
    display_name: str
    role: str


# ---------- 家庭与房间 ----------
class HomeCreate(BaseModel):
    name: str = Field(max_length=80)
    address: str = ""
    area_m2: float = 0.0


class HomeOut(ORMModel):
    id: int
    name: str
    address: str
    area_m2: float
    created_at: datetime


class RoomCreate(BaseModel):
    name: str = Field(max_length=50)
    floor: int = 1


class RoomOut(ORMModel):
    id: int
    home_id: int
    name: str
    floor: int


# ---------- 设备 ----------
class DeviceCreate(BaseModel):
    name: str = Field(max_length=80)
    type: str = "other"
    room_id: int | None = None
    brand: str = ""
    rated_power_w: float = 0.0
    standby_power_w: float = 0.0
    controllable: bool = True


class DeviceUpdate(BaseModel):
    name: str | None = None
    room_id: int | None = None
    brand: str | None = None
    rated_power_w: float | None = None
    standby_power_w: float | None = None
    controllable: bool | None = None
    is_online: bool | None = None
    schedule_enabled: bool | None = None


class DeviceOut(ORMModel):
    id: int
    home_id: int
    room_id: int | None
    name: str
    type: str
    brand: str
    rated_power_w: float
    standby_power_w: float
    is_online: bool
    is_on: bool
    controllable: bool
    schedule_enabled: bool


class DeviceToggle(BaseModel):
    is_on: bool


# ---------- 遥测 ----------
class TelemetryOut(ORMModel):
    id: int
    device_id: int
    ts: datetime
    power_w: float
    energy_kwh: float
    voltage: float
    current_a: float


class TelemetryPoint(BaseModel):
    ts: datetime
    power_w: float
    energy_kwh: float


# ---------- 能耗 ----------
class TariffOut(ORMModel):
    id: int
    name: str
    start_hour: int
    end_hour: int
    price_per_kwh: float
    color: str


class DeviceEnergy(BaseModel):
    device_id: int
    name: str
    type: str
    energy_kwh: float
    cost: float
    share: float


class RoomEnergy(BaseModel):
    room_id: int | None
    name: str
    energy_kwh: float
    cost: float


class DailyEnergy(BaseModel):
    date: str
    energy_kwh: float
    cost: float


class EnergySummary(BaseModel):
    home_id: int
    days: int
    total_kwh: float
    total_cost: float
    avg_daily_kwh: float
    peak_hour_kwh: float
    valley_hour_kwh: float
    by_device: list[DeviceEnergy]
    by_room: list[RoomEnergy]
    daily: list[DailyEnergy]
    hourly: list[float]


# ---------- 告警 ----------
class AlertOut(ORMModel):
    id: int
    home_id: int
    device_id: int | None
    type: str
    severity: str
    message: str
    value: float
    resolved: bool
    created_at: datetime


# ---------- 优化建议 ----------
class OptimizationOut(ORMModel):
    id: int
    home_id: int
    device_id: int | None
    type: str
    title: str
    description: str
    estimated_saving_kwh: float
    estimated_saving_cost: float
    status: str
    created_at: datetime


class Dashboard(BaseModel):
    home_id: int
    today_kwh: float
    today_cost: float
    week_kwh: float
    week_cost: float
    month_kwh: float
    month_cost: float
    online_devices: int
    total_devices: int
    active_devices: int
    open_alerts: int
    suggestions: int
    potential_saving_cost: float
    hourly_power: list[float]
    device_ranking: list[DeviceEnergy]


class SimulateRequest(BaseModel):
    minutes: int = Field(default=5, ge=1, le=1440)
    steps: int = Field(default=12, ge=1, le=288)


Token.model_rebuild()
