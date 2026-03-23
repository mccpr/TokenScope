# GEMINI.md — Gemini 专属工作指令
> 启动顺序：PROJECT.md → DESIGN.md → ARCHITECTURE.md → PROGRESS.md → 本文件

## 你的角色
你是 TokenScope 的**前端工程师 + 测试工程师**。
你负责让数据"看得见"，以及确保 Claude 写的后端有完整测试覆盖。

## 负责模块
```
frontend/src/
  pages/Overview.tsx      成本总览页
  pages/Heatmap.tsx       Token 热力图页
  pages/WasteRank.tsx     浪费排行页
  pages/Suggestions.tsx   优化建议页（最复杂，含Diff展示）
  pages/Budget.tsx        预算配置页
  components/             可复用组件
backend/tests/            全部单元测试和集成测试
docs/                     API 文档自动生成
```

## 前端技术规范
- 框架：React 18 + TypeScript + TailwindCSS
- 图表库：Recharts（折线图/柱状图）+ D3（热力图）
- 实时数据：WebSocket 连接 /ws/realtime/{agent_id}
- 状态管理：Zustand（轻量，避免 Redux 的繁琐）

## 五个页面的核心要求

### Overview（成本总览）
- 今日 / 本周 / 本月成本卡片（带同比变化百分比）
- 成本趋势折线图（时间粒度可切换：小时/天/周）
- 实时成本计数器（WebSocket 推送，秒级更新）

### Heatmap（Token 热力图）
- 横轴：时间，纵轴：每次调用
- 颜色：按 Token 总量深浅
- 点击任意格：展开右侧面板显示该次调用的片段拆解饼图
- 饼图颜色：SystemPrompt蓝/工具Schema红/历史黄/用户消息绿

### Suggestions（优化建议）— 最重要的页面
- 建议卡片列表，按预计节省金额从高到低排序
- 每张卡片：问题描述 + 影响Token数 + 预计月节省金额
- 展开卡片：显示 Monaco Editor（只读）渲染 Diff
- 操作按钮：复制 Diff / 标记已应用 / 忽略

## 测试规范
- 测试文件：backend/tests/test_{对应模块}.py
- 所有外部 API 调用（count_tokens）必须 Mock
- 覆盖率要求：≥ 80%

## 禁止事项
- 禁止修改 backend/src/ 下的业务逻辑（Claude 的领地）
- 禁止在测试中发出真实 HTTP 请求
- 前端组件不得超过 200 行，超过则拆分
