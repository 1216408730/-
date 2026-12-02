# 系统设计

## 1. 总体架构

采用 **前后端分离 + 分层架构**（BCE 思想的工程化落地）：

```
┌─────────────────────────────────────────────┐
│  表现层  Vue 3 + ECharts（frontend/）        │
│  登录 / 概览 / 设备 / 能耗 / 告警 / 优化      │
└───────────────────┬─────────────────────────┘
                    │ HTTP + JSON（JWT）
┌───────────────────▼─────────────────────────┐
│  接口层  FastAPI Routers（api/）             │
│  参数校验(Pydantic) · 鉴权 · 资源归属校验     │
└───────────────────┬─────────────────────────┘
┌───────────────────▼─────────────────────────┐
│  业务层  Services（services/）               │
│  能耗统计 · 优化规则 · 功耗模拟 · 演示数据    │
└───────────────────┬─────────────────────────┘
┌───────────────────▼─────────────────────────┐
│  数据层  SQLAlchemy ORM + SQLite             │
└─────────────────────────────────────────────┘
```

**为什么这样分**：评分点要求「架构合理、技术选型得当」。把统计与规则放在 services 里，
路由只做参数与鉴权，后续接入真实设备（MQTT/HTTP 上报）时只需替换数据写入源，
统计与建议逻辑不动 —— 这是可维护性的核心。

## 2. 静态结构（类图）

```mermaid
classDiagram
    class User {
        +int id
        +str username
        +str password_hash
        +str role
        +list~Home~ homes
    }
    class Home {
        +int id
        +str name
        +str address
        +float area_m2
        +list~Room~ rooms
        +list~Device~ devices
    }
    class Room {
        +int id
        +str name
        +int floor
    }
    class Device {
        +int id
        +str name
        +str type
        +float rated_power_w
        +float standby_power_w
        +bool is_online
        +bool is_on
        +bool controllable
        +list~Telemetry~ telemetry
    }
    class Telemetry {
        +int id
        +datetime ts
        +float power_w
        +float energy_kwh
    }
    class Alert {
        +int id
        +str type
        +str severity
        +str message
        +bool resolved
    }
    class Optimization {
        +int id
        +str type
        +str title
        +float estimated_saving_kwh
        +float estimated_saving_cost
        +str status
    }
    class Tariff {
        +str name
        +int start_hour
        +int end_hour
        +float price_per_kwh
    }

    User "1" --> "*" Home
    Home "1" --> "*" Room
    Home "1" --> "*" Device
    Room "1" --> "*" Device
    Device "1" --> "*" Telemetry
    Home "1" --> "*" Alert
    Home "1" --> "*" Optimization
    Device "1" --> "*" Alert
```

## 3. 动态行为（顺序图）

### 3.1 远程开关设备（UC-04）

```mermaid
sequenceDiagram
    participant U as 用户
    participant V as Vue 前端
    participant A as DevicesAPI
    participant S as Session(DB)
    U->>V: 点击「开启」
    V->>A: POST /api/devices/{id}/toggle {is_on:true}
    A->>S: 查询设备并校验 home.owner
    alt 设备离线或不可控
        A-->>V: 400 {detail}
        V-->>U: Toast 提示
    else 正常
        A->>S: device.is_on = true; commit
        A-->>V: DeviceOut
        V-->>U: 列表状态更新为「运行中」
    end
```

### 3.2 查看能耗统计（UC-06）

```mermaid
sequenceDiagram
    participant V as 前端
    participant E as EnergyAPI
    participant G as energy.summarize
    participant D as SQLite
    V->>E: GET /api/homes/{id}/energy/summary?days=7
    E->>G: summarize(home_id, days)
    G->>D: SELECT telemetry JOIN devices WHERE home_id AND ts>=start
    D-->>G: [Telemetry...]
    loop 逐条累计
        G->>G: 总电量/费用、按设备、按房间、按日、按小时、峰谷
    end
    G-->>E: EnergySummary
    E-->>V: JSON
    V->>V: 渲染柱状图/饼图/房间表
```

### 3.3 生成节能建议（UC-08）

```mermaid
sequenceDiagram
    participant V as 前端
    participant O as OptimizationsAPI
    participant R as optimizer.generate
    participant D as DB
    V->>O: POST /homes/{id}/optimizations/generate
    O->>R: generate(home_id, days=7)
    R->>D: 近 7 天遥测（按设备聚合、峰时聚合）
    R->>R: 规则1 峰谷转移
    R->>R: 规则2 待机功耗
    R->>R: 规则3 高耗能设备
    R->>R: 规则4 定时策略
    R->>D: 删除旧 new 建议，写入新建议
    R-->>O: List[Optimization]
    O-->>V: 建议列表（按预计节省降序）
```

## 4. 关键算法与规则

### 4.1 分时电价

| 时段 | 时间 | 单价（元/kWh） |
|---|---|---|
| 谷时 | 23:00–08:00 | 0.35 |
| 平时 | 08:00–18:00、22:00–23:00 | 0.65 |
| 峰时 | 18:00–22:00 | 1.05 |

费用 = Σ(每条遥测电量 × 该时刻对应单价)。

### 4.2 异常用电检测

对每个设备计算：`ratio = 今日电量 / 近 7 天日均电量`，当 `ratio ≥ 1.6` 且今日电量 ≥ 0.1 kWh
时生成告警，同一天同一设备去重。

### 4.3 节能规则

| 规则 | 触发条件 | 预计节省 |
|---|---|---|
| 峰谷转移 | 可控设备峰时占比 ≥ 25% 且峰时电量 ≥ 0.3 kWh | 峰时电量 × 50% × (1.05−0.35) |
| 待机功耗 | 待机功率 ≥ 2 W | 待机功率 × 24 × 7 / 1000 |
| 高耗能设备 | 空调/热水器/冰箱且占比 ≥ 20% | 该设备电量 × 8% |
| 定时策略 | 可控、已开定时开关、周电量 ≥ 1 kWh | 该设备电量 × 5% |

## 5. 数据库设计

### users

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK | 主键 |
| username | VARCHAR(50) UNIQUE | 登录名 |
| password_hash | VARCHAR(200) | PBKDF2-SHA256，`salt$hash` |
| display_name | VARCHAR(50) | 显示名 |
| role | VARCHAR(20) | user / admin |
| created_at | DATETIME | 创建时间 |

### homes / rooms / devices

| 表 | 关键字段 | 说明 |
|---|---|---|
| homes | owner_id, name, address, area_m2 | 家庭，归属用户 |
| rooms | home_id, name, floor | 房间，`(home_id,name)` 唯一 |
| devices | home_id, room_id, name, type, rated_power_w, standby_power_w, is_online, is_on, controllable, schedule_enabled | 设备 |

### telemetry

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK | 主键 |
| device_id | FK devices | 设备 |
| ts | DATETIME | 采样时刻（东八区） |
| power_w | FLOAT | 瞬时功率 |
| energy_kwh | FLOAT | 本区间电量 = power × 分钟 / 60 / 1000 |
| voltage / current_a | FLOAT | 电压/电流 |

索引：`(device_id, ts)`、`(ts)`。

### alerts / optimizations / tariffs

| 表 | 关键字段 |
|---|---|
| alerts | home_id, device_id, type(overload/offline/anomaly), severity, message, value, resolved |
| optimizations | home_id, device_id, type, title, description, estimated_saving_kwh, estimated_saving_cost, status(new/applied/dismissed) |
| tariffs | name, start_hour, end_hour, price_per_kwh, color |

## 6. 关键设计取舍

1. **SQLite 而非 MySQL**：课程演示零配置；SQLAlchemy 抽象后换库只需改 `DATABASE_URL`。
2. **纯静态前端**：不引入 Node 构建链，`Vue 全局构建 + ECharts` 直接由 FastAPI 托管，
   Codespaces 里一条命令即可跑；代价是没有组件化工程，适合原型规模。
3. **模拟遥测**：把「数据来源」隔离在 `services/simulator.py`，将来接真实插座只替换写入端。
4. **规则型优化建议**：可解释、可测试；相比黑盒模型更适合课程答辩，也便于后续替换为
   「基于历史数据的个性化模型」。

## 7. 部署视图

```mermaid
flowchart LR
    subgraph Client[浏览器]
        B[Vue3 + ECharts]
    end
    subgraph Server[FastAPI 进程]
        R[Routers]
        S[Services]
        O[SQLAlchemy]
    end
    DB[(SQLite app.db)]
    B -- HTTP/JSON + JWT --> R
    R --> S --> O --> DB
    R -- 静态文件 --> B
```

部署形态：单进程同时提供 API 与静态前端；Docker 镜像基于 `python:3.12-slim`，
数据卷挂载 `backend/data` 持久化 SQLite 文件；Codespaces 通过 devcontainer 自动安装依赖并转发 8000 端口。
