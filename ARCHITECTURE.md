# ARCHITECTURE.md — 技术决策记录（ADR）

---

## ADR-001：为什么用 Plugin Hook 而不是代理层拦截

**决策**：通过 OpenClaw Plugin Hook 生命周期接入，而非在 HTTP 代理层拦截
**状态**：已采纳

**原因**：
OpenClaw 最新版（2026.3.2）原生暴露了 llm_input、afterTurn、before_tool_call、after_tool_call 等完整 Hook，携带 runId 和 toolCallId 关联标识。相比代理层拦截，Plugin Hook 方案有三个决定性优势：

第一，完全零侵入——不修改任何现有配置，不影响主流程性能，Hook 回调异步执行，延迟 < 1ms。

第二，数据更丰富——代理层只能拿到 HTTP 请求体，Plugin Hook 可以拿到 OpenClaw 内部上下文，包括 agentId、channel、sessionKey、runId 等关联字段，这是归因分析的关键。

第三，官方支持——Hook 是 OpenClaw 官方设计的扩展点，稳定性和兼容性有保证，不依赖私有 API 或未文档化行为。

**代价**：需要用 TypeScript 写 OpenClaw Plugin，增加了一个技术栈。这是可接受的，Plugin 代码量很小（< 200 行）。

---

## ADR-002：为什么用差值法做 Token 拆解而不是本地分词

**决策**：使用 Anthropic 官方 count_tokens API + 差值法，而不是本地 tiktoken
**状态**：已采纳

**原因**：
本地分词库（tiktoken）是 OpenAI 的 BPE 分词器，和 Anthropic Claude 的分词逻辑不一致，误差可达 15-30%。对于一个声称"精确拆解"的工具，15% 的误差是不可接受的。

count_tokens API 是 Anthropic 官方提供的精确计数接口，免费调用，有独立的速率限制（不占用正式调用配额），结果和实际收费完全一致。

5 次差值法调用的总额外成本为 0（免费 API），但换来了 100% 精确的片段归因，这是核心竞争力。

**注意事项**：
每次拆解需要 5 次 API 调用，需要做异步批处理，避免阻塞主流程。建议在 afterTurn Hook 后 5 秒延迟批量执行。

---

## ADR-003：为什么选 TimescaleDB 而不是普通 PostgreSQL 或 ClickHouse

**决策**：TimescaleDB 作为主存储
**状态**：已采纳

**原因**：
Token 消耗数据是典型的时序数据——每次调用产生一条记录，查询模式几乎全是时间范围聚合（今日成本、本周趋势、每小时平均）。

TimescaleDB 是 PostgreSQL 的超集，在时序查询上比原生 PostgreSQL 快 10-100 倍，同时完全兼容 PostgreSQL 的 JSONB、UUID、全文搜索等功能，不需要学习新的查询语法。

ClickHouse 虽然性能更强，但运维复杂度高，对于初期日均 1000 条记录的规模完全大材小用。TimescaleDB 在普通 VPS 上可以轻松撑到每天 100 万条记录。

---

## ADR-004：为什么优化建议用 Claude Haiku 而不是规则引擎

**决策**：浪费检测用规则引擎，优化建议生成用 Claude Haiku
**状态**：已采纳

**原因**：两件事的性质不同。

浪费检测（"是否存在问题"）是结构化判断，用规则引擎快速、可靠、零成本、结果可解释。五种浪费模式（W001-W005）都有明确的阈值定义，规则引擎完全够用。

优化建议生成（"怎么修"）是创意性任务——需要理解 Prompt 的语义，识别冗余表达，生成精简但等效的替代版本。这是 LLM 的强项，规则引擎做不到。

Haiku 而不是 Sonnet 的原因：生成优化建议是简单的文本改写任务，Haiku 完全够用，成本是 Sonnet 的 1/12。TokenScope 自己也要控制 Token 成本。

---

## ADR-005：前端为什么用 React 而不是 Grafana 模板

**决策**：自建 React 前端，不用 Grafana
**状态**：已采纳

**原因**：
Grafana 适合纯数据监控（折线图、柱状图），但 TokenScope 的核心价值是"优化建议的交互"——用户需要点击查看 Diff、标记建议已应用、一键复制精简后的 Prompt。这类交互 Grafana 做不到。

另外，Token 热力图（堆叠柱状图，每个片段可点击展开）也需要自定义组件，Grafana 的图表库不够灵活。

**代价**：需要 Gemini 写 3 天前端代码。使用 Recharts + TailwindCSS 可以快速出图，复杂度可控。

---

## ADR-006：异步架构设计

**决策**：数据采集同步接收，拆解分析全部异步
**状态**：已采纳

**原因**：
Token 拆解需要 5 次 API 调用，总耗时约 500ms-2s。如果同步执行，Plugin Hook 的响应时间会超过 OpenClaw 的 Hook 超时阈值，影响主 Agent 流程。

架构设计：
```
Plugin Hook → 同步写入 Redis Queue（< 1ms）→ 立即返回
                          ↓
              Celery Worker 异步消费（后台处理）
                          ↓
              写入 TimescaleDB + 触发告警 + 推送 WebSocket
```

这样 Plugin 对主流程的影响几乎为零，同时保证了分析的完整性。
