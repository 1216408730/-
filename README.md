# 智能家居设备管理与能耗优化平台

> 《高级软件工程》项目实践 · 题目 25

一个可运行的全栈原型：管理家庭设备、采集用电遥测、统计能耗与电费、发现异常用电，
并给出可执行的节能建议。

## 功能一览

| 模块 | 能力 |
|---|---|
| 设备管理 | 设备增删改查、房间归属、在线/离线、远程开关、按房间/类型筛选 |
| 遥测采集 | 每 5 分钟一条功率/电量记录，支持模拟推进（演示用） |
| 能耗分析 | 按日/设备/房间统计用电量与费用，峰谷分时电价，24 小时功率曲线 |
| 告警中心 | 过载、离线、异常用电（今日用电 ≥ 近 7 天日均 1.6 倍），支持处理闭环 |
| 优化建议 | 峰谷转移、待机功耗、高耗能设备、定时策略四类规则，给出预计节省 |
| 仪表盘 | 今日/本周/本月用电与费用、在线设备、告警数、节能潜力 |

## 技术栈

- **后端**：Python 3.12+ / FastAPI / SQLAlchemy 2.x / SQLite
- **前端**：Vue 3（全局构建）+ ECharts 5，纯静态、无需打包
- **认证**：JWT（PyJWT）
- **部署**：Docker / devcontainer（GitHub Codespaces 一键启动）

## 快速开始

### 方式一：本地脚本（Windows）

```bat
start.bat
```

### 方式二：本地脚本（macOS / Linux）

```bash
./start.sh
```

### 方式三：手动启动

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --reload --port 8000
```

### 方式四：Docker

```bash
docker compose up --build
```

### 方式五：GitHub Codespaces

仓库内置 `.devcontainer/devcontainer.json`，在 GitHub 上点击 **Code → Codespaces**
即可获得装好依赖的环境，执行 `cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000`。

打开 <http://127.0.0.1:8000> 进入前端，接口文档在 <http://127.0.0.1:8000/docs>。

**演示账号**：`demo` / `demo123`（首次启动自动写入 7 天演示数据）

## 项目结构

```
smart_home_platform/
├─ backend/
│  ├─ app/
│  │  ├─ api/          # 路由：auth/homes/devices/energy/alerts/optimizations/dashboard/simulate
│  │  ├─ core/         # 配置、JWT、时间工具
│  │  ├─ db/           # 引擎与会话
│  │  ├─ models.py     # ORM 模型（8 张表）
│  │  ├─ schemas.py    # Pydantic 模型
│  │  ├─ services/     # 能耗统计、优化规则、功耗模拟、演示数据
│  │  └─ main.py       # 应用入口（挂载前端静态目录）
│  ├─ tests/           # pytest 接口测试
│  └─ requirements.txt
├─ frontend/
│  ├─ index.html
│  ├─ assets/          # app.js / style.css
│  └─ vendor/          # Vue、ECharts（本地化，无需外网）
├─ docs/               # 需求、设计、API 文档与截图
├─ .devcontainer/
├─ Dockerfile
└─ docker-compose.yml
```

## 主要接口

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/auth/login` | 登录，返回 JWT |
| GET | `/api/homes/{id}/dashboard` | 首页聚合数据 |
| GET | `/api/homes/{id}/devices` | 设备列表（支持筛选） |
| POST | `/api/devices/{id}/toggle` | 开关设备 |
| GET | `/api/devices/{id}/telemetry?hours=24` | 设备遥测 |
| GET | `/api/homes/{id}/energy/summary?days=7` | 能耗汇总 |
| GET | `/api/homes/{id}/alerts` | 告警列表 |
| POST | `/api/homes/{id}/alerts/scan` | 扫描异常用电 |
| POST | `/api/homes/{id}/optimizations/generate` | 生成节能建议 |
| POST | `/api/homes/{id}/simulate` | 推进模拟数据 |

完整定义见 `/docs`（Swagger UI）与 `docs/api.md`。

## 测试

```bash
cd backend
pytest -q
```

## 设计文档

- [需求分析与用例](docs/requirements.md)
- [系统设计（架构 / 类图 / 顺序图 / 数据库）](docs/design.md)
- [接口文档](docs/api.md)

## 截图

![概览](docs/shot_dashboard.png)
![能耗分析](docs/shot_energy.png)
![优化建议](docs/shot_optimizations.png)

## 说明

- 遥测数据由 `services/simulator.py` 按设备类型与时段生成，用于演示；接入真实智能插座时，
  只需把 `Telemetry` 的写入源替换为 MQTT/HTTP 上报即可。
- 演示数据在数据库为空时自动写入；删除 `backend/data/app.db` 可重置。

## 常见问题

### Windows 上 `start.bat` 卡在 "Installing dependencies..."

**原因**：项目放在含中文的路径下（如 `D:\办公\...\存放的文件\...`）时，若把虚拟环境建在
项目内（`.venv`），pip 会在解析依赖阶段卡死，CPU 空转且不报错。

**解决**：`start.bat` / `run.bat` 已改为把虚拟环境放在**纯英文路径**：
优先复用 `D:\smart_home_venv`，不存在则建到 `%LOCALAPPDATA%\smart_home_venv`。
项目代码本身仍可放在中文目录。

也可手动指定：设置环境变量 `SMART_HOME_VENV=D:\your_venv` 后再运行脚本。

## UML 图

`docs/diagrams/` 下是系统用例图、类图与三张顺序图的 PNG，源文件为同目录的 `.mmd`
（Mermaid 文本），可用 `npx @mermaid-js/mermaid-cli -i xxx.mmd -o xxx.png` 重新渲染。

生成报告时这些图会自动嵌入（见 `docs/build_project_report.py`）。

#团队成员
| 成员 | 分工 |
| ---- | ---- |
| 刘昌雨（组长） | 前端页面、工程化与部署、报告统筹 |
| 胡文阔 | 家庭与设备管理模块 |
| 张利洋 | 能耗统计与电费计算 |
| 宋俊杰 | 告警与节能优化建议 |

