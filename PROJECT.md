# PROJECT.md — TokenScope 项目入口
> 所有 AI 模型每次启动必须首先读取此文件

## 文档导航（按阅读顺序）

| 文件 | 内容 | 必读对象 |
|------|------|---------|
| PROJECT.md | 索引（本文件）| 所有模型 |
| DESIGN.md | 产品需求 + 完整架构设计 | 所有模型 |
| ARCHITECTURE.md | 技术选型决策记录（ADR）| 所有模型 |
| PROGRESS.md | 实时任务进度 + 跨模型交接 | 所有模型 |
| CLAUDE.md | Claude 专属指令（后端核心）| Claude |
| GEMINI.md | Gemini 专属指令（前端+测试）| Gemini |
| CODEX.md | Codex 专属指令（Review+部署）| Codex |
| SKILLS.md | 工具调用技能描述 | 所有模型 |

## 项目基本信息

**项目名称**：TokenScope
**副标题**：OpenClaw Token 成本白盒分析与优化平台
**核心价值**：把 OpenClaw 的 Token 消耗从黑盒变白盒，提供 BI 展示和自动优化建议
**技术栈**：Python 3.12 / FastAPI / TimescaleDB / Redis / React 18 / Docker
**切入点**：OpenClaw Plugin Hook 生命周期原生接入，零侵入

## 启动指令模板（每次必须这样开头）

```
请按顺序读取：PROJECT.md → DESIGN.md → ARCHITECTURE.md → PROGRESS.md → {你的AGENT.md}
读完后用 3 句话说明：当前任务状态、下一步要做什么、有无阻塞问题。
```

## 模型分工一句话总结
- Claude  = 数据采集层 + Token 拆解引擎 + 优化建议服务（后端大脑）
- Gemini  = React BI 看板 + 测试用例 + API 文档生成（前端+质量）
- Codex   = Code Review + Docker 部署 + CI/CD 流水线（发布守门）
