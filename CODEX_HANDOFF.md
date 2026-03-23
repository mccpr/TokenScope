# 给 Codex 的工作指南 - M1 基础设施 + M9 部署

**交接日期**: 2026-03-20 11:45
**交接者**: Claude
**状态**: 准备就绪，等待 Codex 接手

---

## 🎯 你的任务（两个模块）

### M1：基础设施建设（容器 + 数据库 + 消息队列）
### M9：部署与性能（CI/CD + Docker + 测试）

---

## ✅ 已完成的工作（无需你做）

### 后端服务
- ✅ FastAPI 应用框架（8 个路由文件，26 个 API 端点）
- ✅ 5 个核心服务（Token 拆解、浪费检测、优化建议、预算告警、数据采集）
- ✅ 7 个数据库表（SQLAlchemy ORM 定义完成）
- ✅ 78 个单元测试（覆盖所有服务和 API）

### 前端应用
- ✅ React + TypeScript 完整前端（5 页面 + 6 组件）
- ✅ Zustand 状态管理 + Axios API 封装
- ✅ WebSocket 实时数据连接

### 插件与其他
- ✅ OpenClaw Plugin（3 个文件，完整实现）
- ✅ 成本估算和数据收集

---

## 🔧 你需要立即着手的工作

### 第一阶段：containers & 本地开发环境（1-2 天）

#### 1. docker-compose.yml 创建
需要 5 个服务：

```yaml
version: '3.10'
services:
  fastapi:
    image: python:3.12-slim
    # 运行 backend/src/main.py
    # 需要挂载 backend/ 目录
    # 暴露 8000 端口
    depends_on:
      - postgres
      - redis

  postgres:
    image: timescale/timescale-docker:2.14-pg15
    # 初始化脚本需要创建数据库 + 所有表
    # 需要挂载初始化脚本（从 SQLAlchemy models 生成）

  redis:
    image: redis:7-alpine
    # Celery broker
    # 暴露 6379 端口

  celery-worker:
    image: python:3.12-slim
    # 运行 celery -A backend.workers worker
    # 用于异步任务（advisor 生成建议、alerter 推送通知）
    depends_on:
      - redis

  nginx:
    image: nginx:alpine
    # 反向代理 FastAPI + 前端
    # 配置 CORS、gzip、缓存策略
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./frontend/dist:/usr/share/nginx/html
```

**关键文件需补充**：
- `backend/docker-entrypoint.sh` - FastAPI 启动脚本
- `backend/alembic/` - 数据库迁移（Alembic）
- `docker-compose.override.yml` - 开发环境覆盖（卷挂载）
- `nginx.conf` - Nginx 配置

#### 2. 数据库初始化脚本
```bash
# 从 SQLAlchemy models 自动生成迁移
alembic init backend/alembic
alembic revision --autogenerate -m "Initial schema"

# 需要创建初始化脚本：backend/init-db.sh
# 该脚本应该：
# 1. 创建 timescaledb 扩展
# 2. 运行 alembic upgrade head
# 3. 创建初始数据（用户、配置等）
```

#### 3. 环境变量模板
创建 `.env.example`：
```bash
# 数据库
DATABASE_URL=postgresql://tokenscope:password@postgres:5432/tokenscope
TIMESCALEDB_ENABLED=true

# API 密钥
ANTHROPIC_API_KEY=sk-...
TELEGRAM_BOT_TOKEN=...
WECHAT_WEBHOOK_URL=...

# Redis
REDIS_URL=redis://redis:6379

# Celery
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/1

# 前端
FRONTEND_URL=http://localhost:3000
```

---

### 第二阶段：CI/CD 设置（M9）（1-2 天）

#### 1. GitHub Actions 工作流
创建 `.github/workflows/`：

**test.yml** - PR 自动测试
```yaml
on: [pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: timescale/timescale-docker:2.14-pg15
      redis:
        image: redis:7-alpine
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.12'
      - uses: actions/setup-node@v3
        with:
          node-version: '18'

      - name: Install dependencies
        run: |
          pip install -r backend/requirements.txt
          cd frontend && npm install

      - name: Run backend tests
        run: |
          pytest --cov=backend/src --cov-fail-under=80

      - name: Run frontend tests
        run: |
          cd frontend && npm run test:coverage

      - name: Security scanning (Python)
        run: |
          pip install bandit safety
          bandit -r backend/src
          safety check

      - name: Security scanning (Node)
        run: |
          cd frontend && npm audit
```

**build-deploy.yml** - 推送到 main 时构建和部署
```yaml
on:
  push:
    branches: [main]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Build Docker images
        run: |
          docker build -t tokenscope-backend:latest -f backend/Dockerfile backend/
          docker build -t tokenscope-frontend:latest -f frontend/Dockerfile frontend/

      - name: Push to registry
        run: |
          docker tag tokenscope-backend:latest ${{ secrets.REGISTRY }}/tokenscope-backend:latest
          docker push ${{ secrets.REGISTRY }}/tokenscope-backend:latest
```

#### 2. 生产级 Dockerfile

**backend/Dockerfile**
```dockerfile
# 多阶段构建
FROM python:3.12-slim as base
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 最终阶段
FROM base
COPY backend/src /app/src
COPY backend/alembic /app/alembic

EXPOSE 8000
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**frontend/Dockerfile**
```dockerfile
FROM node:18-alpine as builder
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

---

### 第三阶段：性能测试与监控（M9）（1 天）

#### 1. 性能测试脚本
创建 `backend/tests/performance_test.py`：
```python
import asyncio
import time
from unittest.mock import AsyncMock
from backend.src.services.breakdown import TokenBreakdown
from backend.src.services.advisor import OptimizationAdvisor

async def benchmark_breakdown():
    """Token 拆解性能测试，目标 P99 < 100ms"""
    breakdown = TokenBreakdown()

    # Mock anthropic client
    breakdown.anthropic_client = AsyncMock()

    times = []
    for _ in range(100):
        start = time.perf_counter()
        # 执行拆解
        result = await breakdown.breakdown_tokens(...)
        elapsed = (time.perf_counter() - start) * 1000  # ms
        times.append(elapsed)

    p99 = sorted(times)[99]
    assert p99 < 100, f"P99 latency {p99}ms exceeds 100ms target"
    print(f"Breakdown P99: {p99}ms")
```

#### 2. Prometheus 指标集成
```python
# backend/src/metrics.py
from prometheus_client import Counter, Histogram, start_http_server

breakdown_duration = Histogram(
    'breakdown_duration_seconds',
    'Token breakdown latency',
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0]
)

api_requests_total = Counter(
    'api_requests_total',
    'Total API requests',
    ['method', 'endpoint', 'status']
)

# 在 main.py 启动 Prometheus 监听 9090 端口
start_http_server(9090)
```

#### 3. 日志集成
使用 ELK Stack（Elasticsearch + Logstash + Kibana）：
```bash
# docker-compose.yml 中添加
elk:
  image: sebp/elk:latest
  volumes:
    - ./logback.xml:/opt/logback.xml
  ports:
    - "5601:5601"  # Kibana
```

---

## 📋 关键文件清单

### 需要创建的文件

```
.github/workflows/
  ├── test.yml              # PR 测试
  ├── build-deploy.yml      # 构建部署
  └── performance-test.yml  # 性能测试

backend/
  ├── docker-entrypoint.sh  # Docker 入口脚本
  ├── Dockerfile            # 生产级 Dockerfile
  ├── init-db.sh            # 数据库初始化
  ├── alembic/              # 数据库迁移
  │   ├── env.py
  │   ├── script.py.mako
  │   └── versions/
  │       └── 0001_initial.py
  ├── nginx.conf            # Nginx 配置（当前缺失）
  ├── requirements.txt      # 需补充 alembic、prometheus-client、python-dotenv
  └── tests/
      ├── performance_test.py
      └── load_test.py

frontend/
  ├── Dockerfile           # 生产级 Dockerfile
  ├── nginx.conf           # Nginx 配置

docker/
  ├── docker-compose.yml   # 完整 compose 文件
  ├── docker-compose.override.yml  # 开发覆盖
  └── .env.example         # 环境变量模板

.env.example               # 根级环境变量模板
```

---

## 🚀 启动顺序

### 本地开发
```bash
# 1. 安装依赖
pip install -r backend/requirements.txt
pip install -r backend/requirements-dev.txt

# 2. 启动 Docker 服务
docker-compose up -d

# 3. 初始化数据库
docker-compose exec postgres bash -c "psql -U tokenscope < /app/init-db.sql"

# 4. 运行迁移
docker-compose exec fastapi alembic upgrade head

# 5. 启动 FastAPI（开发）
cd backend && python -m uvicorn src.main:app --reload --port 8000

# 6. 启动前端（开发）
cd frontend && npm run dev
```

### 生产部署
```bash
# 1. 构建所有镜像
docker-compose build

# 2. 启动所有服务
docker-compose -f docker-compose.yml up -d

# 3. 检查日志
docker-compose logs -f

# 4. 运行数据库迁移
docker-compose exec fastapi alembic upgrade head
```

---

## ⚠️ 关键注意事项

### 数据库
- ✅ **必须使用 TimescaleDB**，不能用普通 PostgreSQL（性能相差 10-100 倍）
- ⚠️ 自动生成的 Token Breakdown 表应是 hypertable
- ⚠️ 初始化脚本需要 CREATE EXTENSION timescaledb

### 异步任务
- ⚠️ advisor.py 中的 suggest_* 方法都是 async，需要通过 Celery 调用
- ⚠️ alerter.py 的 Telegram/WeChat 推送也需要异步，别阻塞主流程
- ⚠️ Redis 必须配置为 Celery broker

### API 限制
- ⚠️ count_tokens API 调用有速率限制，已在 breakdown.py 中做了 100ms 延迟
- ⚠️ 高并发场景下需要在 Celery Worker 中加队列管理

### 认证
- ⚠️ 当前 FastAPI 路由中还没有真正的认证，需要 JWT 或 API Key 中间件
- ⚠️ 生产环境必须加 HTTPS + 认证

---

## 📞 与 Claude 的协议

- Claude 已完成：M2、M3、M4、M5、M6、M7、M8（7 个模块）
- Codex（你）需完成：M1、M9（2 个模块）
- 🎯 目标：3 月 25 日前可以本地完整运行

---

## ✨ 成功标准

### M1 完成时
- [ ] `docker-compose up -d` 启动所有服务
- [ ] PostgreSQL + TimescaleDB 可访问
- [ ] Redis 和 Celery Worker 正常运行
- [ ] FastAPI 可在 localhost:8000 访问
- [ ] 前端可在 localhost:3000 访问
- [ ] WebSocket 连接正常

### M9 完成时
- [ ] GitHub Actions 自动测试通过（每个 PR）
- [ ] 单元测试覆盖率 ≥ 80%
- [ ] Token 拆解 P99 延迟 < 100ms
- [ ] API 端点 P99 延迟 < 200ms
- [ ] Dockerfile 构建通过，镜像大小 < 500MB
- [ ] 安全扫描通过（bandit、npm audit）
- [ ] 性能基准建立（可用于监控）

---

**祝你工作顺利！有任何问题可以参考 CLAUDE.md、CODEX.md 和各服务的具体实现。**
