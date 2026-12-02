# 接口文档

基础地址：`http://127.0.0.1:8000`，交互式文档：`/docs`（Swagger UI）、`/redoc`。

所有业务接口（除登录/注册/健康检查）需在请求头携带：

```
Authorization: Bearer <token>
```

## 认证

| 方法 | 路径 | 说明 | 请求体 |
|---|---|---|---|
| POST | `/api/auth/register` | 注册并登录 | `{username, password, display_name}` |
| POST | `/api/auth/login` | 登录 | `{username, password}` |
| GET | `/api/auth/me` | 当前用户 | — |
| POST | `/api/auth/demo-data` | 写入演示数据（幂等） | — |

登录响应：

```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "user": {"id": 1, "username": "demo", "display_name": "演示用户", "role": "admin"}
}
```

## 家庭与房间

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/homes` | 当前用户的家庭列表 |
| POST | `/api/homes` | 创建家庭 `{name, address, area_m2}` |
| GET | `/api/homes/{home_id}` | 家庭详情（含房间） |
| GET | `/api/homes/{home_id}/rooms` | 房间列表 |
| POST | `/api/homes/{home_id}/rooms` | 新增房间 `{name, floor}` |

## 设备

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/homes/{home_id}/devices?room_id=&type=&online=` | 设备列表（可筛选） |
| POST | `/api/homes/{home_id}/devices` | 新增设备 |
| GET | `/api/devices/{id}` | 设备详情 |
| PATCH | `/api/devices/{id}` | 修改设备（部分字段） |
| DELETE | `/api/devices/{id}` | 删除设备 |
| POST | `/api/devices/{id}/toggle` | 开关 `{is_on: true}` |
| GET | `/api/devices/{id}/telemetry?hours=24` | 遥测序列 |

新增设备请求体：

```json
{
  "name": "主卧空调",
  "type": "ac",
  "room_id": 2,
  "brand": "Demo",
  "rated_power_w": 1500,
  "standby_power_w": 2.0,
  "controllable": true
}
```

## 能耗

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/homes/{home_id}/energy/summary?days=7` | 汇总：总量、费用、峰谷、按设备/房间/日/小时 |
| GET | `/api/homes/{home_id}/energy/timeseries?hours=24` | 功率时序（按采样点聚合） |
| GET | `/api/tariffs` | 分时电价表 |

汇总响应（节选）：

```json
{
  "home_id": 1, "days": 7,
  "total_kwh": 308.116, "total_cost": 239.29,
  "avg_daily_kwh": 44.02,
  "peak_hour_kwh": 110.912, "valley_hour_kwh": 17.829,
  "by_device": [{"device_id":1,"name":"客厅空调","type":"ac","energy_kwh":142.9,"cost":112.1,"share":46.4}],
  "by_room": [{"room_id":1,"name":"客厅","energy_kwh":151.8,"cost":118.7}],
  "daily": [{"date":"2026-12-01","energy_kwh":42.3,"cost":33.1}],
  "hourly": [0.0, "... 24 个平均功率"]
}
```

## 告警

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/homes/{home_id}/alerts?resolved=false&limit=50` | 告警列表 |
| POST | `/api/alerts/{alert_id}/resolve` | 标记已处理 |
| POST | `/api/homes/{home_id}/alerts/scan` | 扫描异常用电，返回 `{created: n}` |

## 优化建议

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/homes/{home_id}/optimizations` | 建议列表 |
| POST | `/api/homes/{home_id}/optimizations/generate` | 重新生成 |
| PATCH | `/api/optimizations/{id}?status=applied` | 采纳 / 忽略（`applied` / `dismissed` / `new`） |

## 仪表盘与模拟

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/homes/{home_id}/dashboard` | 首页聚合 |
| POST | `/api/homes/{home_id}/simulate` | 推进模拟 `{minutes:5, steps:12}` |
| GET | `/api/health` | 健康检查 |

## 错误码

| 状态码 | 含义 |
|---|---|
| 400 | 参数错误（如房间不属于该家庭、设备离线） |
| 401 | 未登录或 token 失效 |
| 404 | 资源不存在或不属于当前用户 |
| 422 | 请求体校验失败（Pydantic） |
