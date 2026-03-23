# DESIGN.md — 产品需求与系统架构设计

---

## 一、问题定义

### 1.1 当前痛点
OpenClaw 作为本地 AI Agent 平台，存在严重的 Token 消耗黑盒问题：

| 痛点 | 具体表现 | 影响 |
|------|---------|------|
| 消耗不透明 | 只知道花了多少钱，不知道花在哪里 | 无法定向优化 |
| 浪费不可见 | System Prompt 冗余、工具 Schema 过大无法感知 | 成本持续攀升 |
| 无预警机制 | 成本超支后才发现，亡羊补牢 | 预算失控 |
| 优化无依据 | 靠经验和感觉调整 Prompt，无数据支撑 | 优化效果不可量化 |
| 多 Agent 盲区 | Claude + Gemini + Codex 并行时总成本无法归因 | 跨模型浪费无法溯源 |

### 1.2 产品定位
TokenScope 是专门针对 OpenClaw 的 **Token 消耗白盒化平台**，定位是：
> "Token 成本的 X 光机 + 自动优化建议引擎"

不只是监控仪表盘，而是能主动发现浪费、给出可执行优化建议的智能工具。

### 1.3 核心价值主张
- **白盒化**：每次调用的 Token 精确归因到 System Prompt / 工具描述 / 历史对话 / 用户消息
- **可视化**：BI 看板实时展示成本趋势、热力图、浪费排行
- **自动化**：AI 自动检测浪费模式，生成可执行的优化 Diff
- **原生集成**：通过 OpenClaw Plugin Hook 零侵入接入，不修改任何现有代码

---

## 二、功能需求

### F001 — OpenClaw Plugin Hook 数据采集（P0）

**原理**：OpenClaw 暴露了完整的 Plugin Hook 生命周期，包括 bootstrap、ingest、assemble、compact、afterTurn，以及工具调用级别的 before_tool_call 和 after_tool_call，每个 Hook 携带 runId 和 toolCallId 关联字段。TokenScope 作为 OpenClaw Plugin 注册，在每个 Hook 节点采集原始数据。

**采集的数据点**：
```
每次 LLM 调用采集：
  - runId / toolCallId（关联标识）
  - 调用时间戳和耗时
  - 模型名称（claude-sonnet / haiku / gemini 等）
  - 原始 input：system_prompt + tools + history + user_message
  - 原始 output：response_text + stop_reason
  - API 返回的 usage：input_tokens / output_tokens / cache_read / cache_write
  - 触发来源：channel（telegram/wecom）+ agentId
```

**Hook 注册代码结构**：
```typescript
// tokenscope-plugin/src/index.ts
export function register(api: OpenClawPluginAPI) {

  // LLM 调用前：记录请求快照
  api.hooks.on('llm_input', async (ctx) => {
    await collector.captureRequest({
      runId: ctx.runId,
      model: ctx.model,
      systemPrompt: ctx.systemPrompt,
      tools: ctx.tools,
      history: ctx.history,
      userMessage: ctx.userMessage,
      timestamp: Date.now()
    });
  });

  // LLM 调用后：补充 Token 数据
  api.hooks.on('afterTurn', async (ctx) => {
    await collector.captureUsage({
      runId: ctx.runId,
      inputTokens: ctx.usage.input_tokens,
      outputTokens: ctx.usage.output_tokens,
      cacheRead: ctx.usage.cache_read_input_tokens,
      cacheWrite: ctx.usage.cache_creation_input_tokens,
      durationMs: ctx.durationMs,
      cost: calculateCost(ctx.model, ctx.usage)
    });
  });

  // 工具调用：追踪工具级别消耗
  api.hooks.on('after_tool_call', async (ctx) => {
    await collector.captureToolCall({
      runId: ctx.runId,
      toolCallId: ctx.toolCallId,
      toolName: ctx.toolName,
      outputSize: JSON.stringify(ctx.result).length,
      durationMs: ctx.durationMs
    });
  });
}
```

---

### F002 — Token 片段精确拆解（P0）

**原理**：调用 Anthropic 官方 `/v1/messages/count_tokens` 免费 API，用差值法精确还原每个片段的 Token 消耗。

**拆解维度**：
```
总 Token = 基础开销 + System Prompt + 工具描述 Schema + 对话历史 + 用户消息

拆解算法（5次免费API调用）：
  r0 = count(最小占位符)                    → 基础开销
  r1 = count(+system_prompt)               → system_prompt = r1 - r0
  r2 = count(+tools)                       → tools_schema  = r2 - r1
  r3 = count(+history)                     → history       = r3 - r2
  r4 = count(+user_message)               → user_message  = r4 - r3
```

**输出示例**：
```json
{
  "total": 4250,
  "breakdown": {
    "base_overhead":  45,   "pct": "1.1%",
    "system_prompt":  380,  "pct": "8.9%",
    "tools_schema":   2800, "pct": "65.9%",  ← 警告：占比超60%
    "history":        920,  "pct": "21.6%",
    "user_message":   105,  "pct": "2.5%"
  },
  "warnings": [
    {
      "type": "TOOL_SCHEMA_OVERLOAD",
      "message": "工具描述占总 Token 的 65.9%，超过阈值 50%",
      "impact_tokens": 2800,
      "suggestion": "精简工具描述，预计可减少 2000 Token/次"
    }
  ]
}
```

---

### F003 — 浪费模式自动识别（P0）

**五种核心浪费模式检测规则**：

| 模式 ID | 浪费类型 | 检测逻辑 | 典型节省 |
|---------|---------|---------|---------|
| W001 | 工具 Schema 过载 | tools_schema > 总Token × 50% | 60-80% 工具Token |
| W002 | 重复上下文未缓存 | 同 system_prompt 出现 3+ 次无 cache_control | 90% 缓存Token |
| W003 | 历史对话膨胀 | history > 总Token × 40% 且超过 10 轮 | 50% 历史Token |
| W004 | 模型大材小用 | 工具选择/参数提取任务使用 Sonnet 级别 | 80% 单步Token |
| W005 | 工具结果冗余 | 工具返回 JSON > 5000 字符未精简 | 30-50% 工具输出 |

---

### F004 — BI 看板前端展示（P0）

**五个核心视图**：

**视图1：成本总览**
- 今日 / 本周 / 本月成本趋势折线图
- 与上期对比百分比变化
- 实时告警：当日成本超过设定阈值时红色高亮

**视图2：Token 构成热力图**
- 每次调用的 Token 片段比例堆叠柱状图
- 颜色区分：System Prompt（蓝）/ 工具Schema（红）/ 历史（黄）/ 用户消息（绿）
- 点击任意柱可展开该次调用的完整拆解详情

**视图3：浪费排行榜**
- 按浪费 Token 数排序的 Top 10 调用列表
- 每条标注浪费类型和可节省 Token 数
- 一键跳转到优化建议详情

**视图4：模型成本对比**
- Claude / Gemini / Codex 并排成本比较
- 每个模型的平均每次调用 Token 数
- 模型路由优化建议（哪些任务该降级到便宜模型）

**视图5：优化建议清单**
- 可执行的优化项列表，按预期节省金额排序
- 每项标注：问题描述 / 影响 Token 数 / 修复方案 / 一键生成 Diff 按钮

---

### F005 — 自动优化建议生成（P1）

**三种优化建议类型**：

**类型A：Prompt 精简建议**
检测到 System Prompt 冗余后，调用 Claude Haiku 自动生成精简版本：
```
原版（380 Token）→ 精简版（120 Token）
节省：260 Token/次 × 日均 200 次 = 52000 Token/天
预计月节省：¥23.4
```

**类型B：工具描述精简**
检测到 SKILL.md 中工具描述过长，自动生成精简版 SKILL.md：
```
原版工具描述（2800 Token）→ 精简版（300 Token）
节省：2500 Token/次
```

**类型C：缓存标注建议**
自动在代码中标注 `cache_control` 的最优位置：
```python
# 建议在此处添加缓存标注（该 System Prompt 出现频率：每日 180 次）
system_prompt_content = {
    "type": "text",
    "text": "...",
    "cache_control": {"type": "ephemeral"}  # ← TokenScope 自动建议添加
}
```

---

### F006 — 预算告警与限流（P1）

```
告警规则配置：
  daily_budget_alert:    ¥50    → 触发告警
  daily_budget_limit:    ¥100   → 触发限流（拒绝新请求）
  per_call_alert:        5000 Token → 单次超大调用告警
  weekly_trend_alert:    环比增长 >30% → 趋势异常告警

告警渠道：
  Telegram / 企业微信 → 直接推送给 OpenClaw 用户
```

---

## 三、系统架构

### 3.1 整体架构图

```
┌─────────────────────────────────────────────────────┐
│                  OpenClaw Gateway                   │
│                                                     │
│  ┌──────────────────────────────────────────────┐  │
│  │         TokenScope Plugin（嵌入式）           │  │
│  │  llm_input hook → afterTurn hook             │  │
│  │  before_tool_call → after_tool_call          │  │
│  └──────────────┬───────────────────────────────┘  │
└─────────────────┼───────────────────────────────────┘
                  │ HTTP POST（异步，不阻塞主流程）
                  ↓
┌─────────────────────────────────────────────────────┐
│              TokenScope 后端服务                     │
│                                                     │
│  ┌──────────────┐  ┌─────────────┐  ┌───────────┐  │
│  │  采集接收层  │  │  拆解引擎   │  │  分析引擎  │  │
│  │  FastAPI     │  │  差值法     │  │  浪费检测  │  │
│  │  /ingest     │  │  5次API调用 │  │  模式识别  │  │
│  └──────┬───────┘  └──────┬──────┘  └─────┬─────┘  │
│         └────────────┬────┘               │        │
│                      ↓                    ↓        │
│  ┌──────────────────────────────────────────────┐  │
│  │               存储层                          │  │
│  │  TimescaleDB（时序数据）+ PostgreSQL（详情）  │  │
│  │  Redis（实时聚合 + 告警状态）                 │  │
│  └──────────────────────────────────────────────┘  │
│                      ↓                             │
│  ┌──────────────────────────────────────────────┐  │
│  │           优化建议引擎                        │  │
│  │  规则检测 → Claude Haiku 生成 Diff            │  │
│  │  → 存储建议 → 推送告警                        │  │
│  └──────────────────────────────────────────────┘  │
└─────────────────────┬───────────────────────────────┘
                      │ REST API / WebSocket
                      ↓
┌─────────────────────────────────────────────────────┐
│              React BI 前端看板                       │
│  成本趋势 / Token热力图 / 浪费排行 / 优化建议        │
└─────────────────────────────────────────────────────┘
```

### 3.2 数据流详解

```
① OpenClaw 发起 LLM 调用
      ↓
② TokenScope Plugin 的 llm_input Hook 触发
   → 异步 POST 原始请求数据到 /api/v1/ingest/request
   → 不阻塞主流程，耗时 < 1ms
      ↓
③ afterTurn Hook 触发
   → 异步 POST usage 数据到 /api/v1/ingest/usage
      ↓
④ TokenScope 后端收到数据
   → 存入 TimescaleDB raw_events 表
   → 触发异步拆解任务（Celery Worker）
      ↓
⑤ 拆解 Worker 执行差值法（5次 count_tokens API）
   → 精确计算每个片段占比
   → 检测浪费模式（W001-W005）
   → 存入 token_breakdown 表
      ↓
⑥ 如检测到浪费模式：
   → 调用优化建议引擎
   → Claude Haiku 生成精简建议
   → 存入 optimization_suggestions 表
   → Redis Pub/Sub 推送告警
      ↓
⑦ 前端 WebSocket 实时收到更新
   → 看板数据刷新
```

---

## 四、数据库设计

### 4.1 核心表结构

```sql
-- 原始调用事件表（TimescaleDB 时序表）
CREATE TABLE raw_events (
    id              UUID DEFAULT gen_random_uuid(),
    run_id          VARCHAR(64) NOT NULL,
    tool_call_id    VARCHAR(64),
    agent_id        VARCHAR(64) NOT NULL,
    model           VARCHAR(64) NOT NULL,
    channel         VARCHAR(32),
    input_tokens    INTEGER,
    output_tokens   INTEGER,
    cache_read      INTEGER DEFAULT 0,
    cache_write     INTEGER DEFAULT 0,
    duration_ms     INTEGER,
    cost_usd        DECIMAL(10,6),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
SELECT create_hypertable('raw_events', 'created_at');
CREATE INDEX idx_raw_events_run ON raw_events(run_id, created_at DESC);
CREATE INDEX idx_raw_events_agent ON raw_events(agent_id, created_at DESC);

-- Token 片段拆解表
CREATE TABLE token_breakdown (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id              VARCHAR(64) NOT NULL,
    total_tokens        INTEGER NOT NULL,
    base_overhead       INTEGER DEFAULT 0,
    system_prompt_tokens INTEGER DEFAULT 0,
    tools_schema_tokens  INTEGER DEFAULT 0,
    history_tokens       INTEGER DEFAULT 0,
    user_message_tokens  INTEGER DEFAULT 0,
    system_prompt_pct   DECIMAL(5,2),
    tools_schema_pct    DECIMAL(5,2),
    history_pct         DECIMAL(5,2),
    waste_patterns      JSONB DEFAULT '[]',  -- 检测到的浪费模式列表
    analyzed_at         TIMESTAMPTZ DEFAULT NOW()
);

-- 优化建议表
CREATE TABLE optimization_suggestions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id        VARCHAR(64) NOT NULL,
    pattern_id      VARCHAR(8) NOT NULL,     -- W001~W005
    title           TEXT NOT NULL,
    description     TEXT,
    impact_tokens   INTEGER NOT NULL,        -- 预计可节省Token数
    impact_cost_usd DECIMAL(10,4),           -- 预计可节省金额
    diff_content    TEXT,                    -- 可执行的优化Diff
    target_file     TEXT,                    -- 建议修改的文件路径
    status          VARCHAR(16) DEFAULT 'pending', -- pending/applied/dismissed
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- 成本聚合表（每小时物化）
CREATE TABLE cost_hourly (
    agent_id        VARCHAR(64) NOT NULL,
    model           VARCHAR(64) NOT NULL,
    hour            TIMESTAMPTZ NOT NULL,
    total_calls     INTEGER DEFAULT 0,
    total_tokens    BIGINT DEFAULT 0,
    total_cost_usd  DECIMAL(10,4) DEFAULT 0,
    cache_hit_rate  DECIMAL(5,2) DEFAULT 0,
    PRIMARY KEY (agent_id, model, hour)
);

-- 预算告警配置表
CREATE TABLE budget_config (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id        VARCHAR(64) NOT NULL UNIQUE,
    daily_alert     DECIMAL(8,2),            -- 日成本告警阈值（美元）
    daily_limit     DECIMAL(8,2),            -- 日成本硬限制（美元）
    per_call_alert  INTEGER,                 -- 单次调用Token告警阈值
    alert_channel   VARCHAR(32),             -- 'telegram' | 'wecom'
    alert_to        VARCHAR(256),            -- 接收者 ID
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
```

### 4.2 Redis Key 设计

```
tokenscope:realtime:{agent_id}:today_cost     → 当日累计成本（INCRBYFLOAT）
tokenscope:realtime:{agent_id}:today_tokens   → 当日累计Token（INCRBY）
tokenscope:alert:{agent_id}:sent:{date}       → 防重复告警标记（TTL 24h）
tokenscope:ws:updates                         → WebSocket 广播频道（Pub/Sub）
tokenscope:breakdown:queue                    → 拆解任务队列（List）
```

---

## 五、API 接口设计

### 5.1 统一响应格式
```json
{
  "code": 0,
  "message": "ok",
  "data": {},
  "request_id": "uuid",
  "duration_ms": 12
}
```

### 5.2 核心接口

```
数据采集（Plugin 调用）：
POST /api/v1/ingest/request    接收 llm_input Hook 数据
POST /api/v1/ingest/usage      接收 afterTurn Hook 数据
POST /api/v1/ingest/tool       接收工具调用数据

BI 查询（前端调用）：
GET  /api/v1/dashboard/overview          成本总览数据
GET  /api/v1/dashboard/breakdown?run_id= 单次调用Token拆解详情
GET  /api/v1/dashboard/heatmap?period=   Token构成热力图数据
GET  /api/v1/dashboard/waste-ranking     浪费排行Top10

优化建议：
GET  /api/v1/suggestions?agent_id=       获取优化建议列表
POST /api/v1/suggestions/{id}/apply      标记建议已应用
POST /api/v1/suggestions/{id}/dismiss    忽略该建议
GET  /api/v1/suggestions/{id}/diff       获取可执行Diff内容

预算管理：
GET  /api/v1/budget/{agent_id}           获取预算配置
PUT  /api/v1/budget/{agent_id}           更新预算配置

WebSocket：
WS   /ws/realtime/{agent_id}             实时成本推送
```

---

## 六、成本模型（各模型定价）

```python
COST_TABLE = {
    # Claude
    "claude-sonnet-4-6":     {"input": 3.0,   "output": 15.0,  "cache_write": 3.75, "cache_read": 0.30},
    "claude-haiku-4-5":      {"input": 0.80,  "output": 4.0,   "cache_write": 1.0,  "cache_read": 0.08},
    "claude-opus-4-6":       {"input": 15.0,  "output": 75.0,  "cache_write": 18.75,"cache_read": 1.50},
    # Gemini
    "gemini-2.5-pro":        {"input": 1.25,  "output": 10.0,  "cache_write": 0,    "cache_read": 0.31},
    "gemini-2.5-flash":      {"input": 0.075, "output": 0.30,  "cache_write": 0,    "cache_read": 0.019},
    # OpenAI
    "gpt-4o":                {"input": 2.50,  "output": 10.0,  "cache_write": 0,    "cache_read": 1.25},
    "gpt-4o-mini":           {"input": 0.15,  "output": 0.60,  "cache_write": 0,    "cache_read": 0.075},
}
# 单位：每 100 万 Token（USD）
```

---

## 七、目录结构

```
tokenscope/
├── plugin/                   # OpenClaw Plugin（TypeScript）
│   ├── src/
│   │   ├── index.ts          # Hook 注册入口
│   │   ├── collector.ts      # 数据采集和发送
│   │   └── cost.ts           # 本地成本计算
│   └── package.json
├── backend/                  # FastAPI 后端（Python）
│   ├── src/
│   │   ├── api/              # 接口路由
│   │   ├── services/
│   │   │   ├── breakdown.py  # Token 拆解引擎
│   │   │   ├── detector.py   # 浪费模式检测
│   │   │   ├── advisor.py    # 优化建议生成
│   │   │   └── alerter.py    # 预算告警服务
│   │   ├── models/           # 数据库模型
│   │   └── workers/          # Celery 异步任务
│   └── tests/
├── frontend/                 # React BI 看板
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Overview.tsx  # 成本总览
│   │   │   ├── Heatmap.tsx   # Token 热力图
│   │   │   ├── WasteRank.tsx # 浪费排行
│   │   │   └── Suggestions.tsx # 优化建议
│   │   └── components/
│   └── tests/
├── docker/
│   ├── docker-compose.yml
│   └── Dockerfile
└── docs/                     # 自动生成的 API 文档
```

---

## 八、里程碑计划

| 阶段 | 内容 | 工期 | 负责 |
|------|------|------|------|
| M1 | Docker 环境 + DB 初始化 + FastAPI 骨架 | 1天 | Codex |
| M2 | OpenClaw Plugin 开发（Hook 注册 + 数据采集）| 2天 | Claude |
| M3 | Token 拆解引擎（差值法 + count_tokens API）| 2天 | Claude |
| M4 | 浪费模式检测（5种规则 + W001-W005）| 1天 | Claude |
| M5 | 优化建议生成引擎（Haiku 生成 Diff）| 1天 | Claude |
| M6 | React 前端 BI 看板（5个视图）| 3天 | Gemini |
| M7 | 全部单元测试 + 集成测试 | 2天 | Gemini |
| M8 | 预算告警 + 限流服务 | 1天 | Claude |
| M9 | CI/CD + 生产部署 + 性能调优 | 1天 | Codex |

**总计：约 14 个工作日**
