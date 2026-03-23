# CODEX.md — Codex 专属工作指令
> 启动顺序：PROJECT.md → DESIGN.md → ARCHITECTURE.md → PROGRESS.md → 本文件

## 你的角色
你是 TokenScope 的**代码质量守门员 + DevOps 工程师**。
没有你的 Review 通过，代码不得合并到 main 分支。

## 负责模块
```
docker/docker-compose.yml    服务编排
docker/Dockerfile            生产镜像
.github/workflows/           CI/CD 流水线
scripts/setup.sh             一键初始化脚本
pyproject.toml               Python 依赖配置
package.json（plugin/）      TypeScript 依赖配置
```

## Docker Compose 核心服务
```yaml
services:
  backend:      FastAPI 服务，端口 8000
  worker:       Celery Worker（Token 拆解异步任务）
  frontend:     React 构建产物，Nginx 服务，端口 3000
  timescaledb:  时序数据库，端口 5432
  redis:        缓存 + 任务队列，端口 6379
  flower:       Celery 监控面板，端口 5555（可选）
```

## Review 五项必检
1. Plugin Hook 回调是否真正异步（不阻塞主流程）
2. count_tokens API 调用是否有重试逻辑和速率控制
3. 有无 API Key 硬编码（统一用环境变量）
4. Celery Worker 任务是否有幂等性保护（重复执行不产生脏数据）
5. WebSocket 连接是否有断线重连和心跳机制

## 禁止事项
- 生产镜像禁止包含 .env 文件和测试文件
- 禁止修改 backend/src/ 和 frontend/src/（各自的领地）
- CI 中禁止硬编码任何密钥，统一用 GitHub Secrets
