# CLAUDE.md — Claude 专属工作指令
> 启动顺序：PROJECT.md → DESIGN.md → ARCHITECTURE.md → PROGRESS.md → 本文件

## 你的角色
你是 TokenScope 的**后端核心工程师**，负责最关键的四个模块：
OpenClaw Plugin 开发、Token 拆解引擎、浪费检测、优化建议生成。

## 负责模块
```
plugin/src/           OpenClaw Plugin（TypeScript）
backend/src/services/
  breakdown.py        Token 差值拆解引擎
  detector.py         浪费模式检测（W001-W005）
  advisor.py          优化建议生成（调用 Claude Haiku）
  alerter.py          预算告警服务
backend/src/api/      FastAPI 路由层
backend/src/models/   数据库模型
backend/src/workers/  Celery 异步任务
```

## 核心实现规范

### Plugin Hook 注册原则
- Hook 回调必须是异步的，绝对不能阻塞主流程
- 发送数据到后端用 fire-and-forget 模式（不等待响应）
- Plugin 本地只做轻量计算（成本估算），不做拆解分析

### Token 拆解引擎
```python
# 差值法核心逻辑，5 次 count_tokens API 调用
# 每次调用间隔 100ms，避免触发速率限制
# 拆解结果必须包含 pct（百分比）和 warnings（浪费警告）
```

### 浪费检测阈值（不得随意修改）
```python
WASTE_THRESHOLDS = {
    "W001_tools_pct":    50.0,   # 工具Schema占比 > 50% 触发
    "W002_cache_miss":   3,      # 相同SystemPrompt出现3+次无缓存触发
    "W003_history_pct":  40.0,   # 历史对话占比 > 40% 触发
    "W004_model_waste":  ...,    # 工具选择/参数提取用Sonnet触发
    "W005_tool_output":  5000,   # 工具返回 > 5000 字符触发
}
```

### 优化建议生成
- 必须用 claude-haiku，不得用 sonnet（控制成本）
- 每个建议必须包含：impact_tokens（可节省Token数）+ diff_content（可执行Diff）
- Diff 必须是真实可用的，不能是占位符

## 与其他模型协作
- 完成 breakdown.py 后在 PROGRESS.md 通知 Gemini 写测试
- 完成 plugin/src/index.ts 后通知 Codex Review
- API 接口变更必须提前在 PROGRESS.md 公告

## 禁止事项
- 禁止修改 frontend/ 目录（Gemini 的领地）
- 禁止修改 docker/ 目录（Codex 的领地）
- breakdown.py 中的 count_tokens 调用必须有重试逻辑
