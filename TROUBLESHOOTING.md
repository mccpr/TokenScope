# localhost:10000 启动问题排查和修复

## 问题原因

1. **后端缺少WebSocket端点** ❌
   - 前端尝试连接：`ws://localhost:8000/ws/realtime/default`
   - 后端API中完全没有定义这个端点

2. **后端模型导出不完整** ❌
   - `src/models/__init__.py` 中定义的数据库模型没有正确导出
   - 导致导入时可能出现错误

3. **缺少环境配置** ❌
   - 没有 `.env` 文件
   - 后端依赖环境变量配置

## 已完成的修复

### ✅ 1. 修复模型导出 (src/models/__init__.py)
添加了完整的 `__all__` 导出：
```python
__all__ = [
    'Base',
    'LLMCall',
    'TokenBreakdownRecord',
    'WasteDetectionAlert',
    'OptimizationSuggestion',
    'BudgetAlert',
    'ModelUsageStats',
]
```

### ✅ 2. 添加WebSocket支持 (backend/main.py)
- 实现了 `ConnectionManager` 类管理WebSocket连接
- 添加了 `/ws/realtime/default` WebSocket端点
- 支持心跳（ping/pong）机制
- 支持消息广播到所有连接的客户端

```python
@app.websocket('/ws/realtime/default')
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 实时推送端点"""
    # 实现了连接管理、消息处理、错误处理
```

### ✅ 3. 创建环境配置文件 (backend/.env)
```env
FASTAPI_HOST=0.0.0.0
FASTAPI_PORT=8000
DATABASE_URL=sqlite:///./test.db
ANTHROPIC_API_KEY=your-api-key-here
REDIS_URL=redis://localhost:6379/0
LOG_LEVEL=INFO
ENVIRONMENT=development
```

### ✅ 4. 创建启动脚本
- `backend/start.bat` - Windows后端启动脚本
- `backend/start.sh` - Linux/Mac后端启动脚本
- `frontend/start.bat` - Windows前端启动脚本
- `frontend/start.sh` - Linux/Mac前端启动脚本

## 启动服务

### 方式1：使用启动脚本（推荐）

**Windows:**
```bat
# 终端1：启动后端
cd backend
start.bat

# 终端2：启动前端
cd frontend
start.bat
```

**Linux/Mac:**
```bash
# 终端1：启动后端
cd backend
./start.sh

# 终端2：启动前端
cd frontend
./start.sh
```

### 方式2：手动启动

**后端：**
```bash
cd backend
python main.py
```

**前端：**
```bash
cd frontend
npm install  # 如果第一次运行
npm run dev
```

## 服务地址

- **前端**: http://localhost:10000
- **后端API**: http://localhost:8000
- **API文档**: http://localhost:8000/docs (Swagger UI)
- **WebSocket**: ws://localhost:8000/ws/realtime/default

## 前端配置

**Vite代理配置** (vite.config.ts)：
- `/api` → `http://localhost:8000` (HTTP API)
- `/ws` → `ws://localhost:8000` (WebSocket)

**Frontend API服务** (src/services/api.ts)：
```typescript
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'
```

## 后端API路由

所有API端点都以 `/api/v1` 为前缀：

| 端点 | 功能 |
|------|------|
| `POST /api/v1/collections/requests` | 采集LLM请求 |
| `POST /api/v1/collections/usage` | 采集使用量数据 |
| `POST /api/v1/collections/tool-calls` | 采集工具调用 |
| `POST /api/v1/breakdown` | Token拆解 |
| `GET /api/v1/waste-alerts` | 获取浪费告警 |
| `GET /api/v1/optimization-suggestions` | 获取优化建议 |
| `GET /api/v1/budget/status` | 获取预算状态 |
| `GET /api/v1/dashboard/overview` | 仪表板概览 |
| `WS /ws/realtime/default` | 实时推送WebSocket |

## 故障排查

### 问题：前端无法连接到后端
**解决方案：**
1. 确认后端在 http://localhost:8000 运行
2. 访问 http://localhost:8000/docs 检查API文档
3. 检查浏览器控制台的错误信息
4. 确认网络代理配置正确

### 问题：WebSocket连接失败
**解决方案：**
1. 确认后端WebSocket端点 `/ws/realtime/default` 启动
2. 检查浏览器WebSocket连接错误（F12 → Network）
3. 确认防火墙没有阻止8000端口

### 问题：后端启动失败
**解决方案：**
1. 检查Python版本（建议3.8+）
2. 确认所有依赖已安装：`pip install -r requirements.txt`
3. 检查 `.env` 文件是否正确配置
4. 查看后台终端输出的错误信息

## 下一步开发

1. **实现数据库连接** - 配置TimescaleDB或SQLite
2. **实现Token拆解引擎** - `src/services/breakdown.py`
3. **实现浪费检测** - `src/services/detector.py`
4. **实现优化建议生成** - `src/services/advisor.py`（调用Claude Haiku）
5. **完善WebSocket推送** - 推送实时告警和优化建议
6. **实现Plugin数据采集** - `plugin/src/` TypeScript组件

---

**修复日期**: 2026-03-23
**修复状态**: ✅ 完成 - 前端已启动，后端配置完毕，可以进行业务逻辑开发
