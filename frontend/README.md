# TokenScope 前端项目

## 快速开始

### 安装依赖
```bash
npm install
```

### 开发模式
```bash
npm run dev
```

前端应用将在 `http://localhost:3000` 启动

### 生产构建
```bash
npm run build
```

### 预览构建
```bash
npm run preview
```

## 项目结构

```
frontend/
  src/
    pages/              # 5个主要页面
      Overview.tsx      # 成本总览
      Heatmap.tsx       # Token热力图
      WasteRank.tsx     # 浪费排行
      Suggestions.tsx   # 优化建议
      Budget.tsx        # 预算配置
    components/         # 可复用组件
      CostCard.tsx      # 成本卡片
      CostTrend.tsx     # 成本趋势图
      TokenPie.tsx      # Token组成饼图
      WasteAlertItem.tsx # 浪费警告项
      SuggestionCard.tsx # 优化建议卡片
      BudgetAlertItem.tsx # 预算告警项
    services/           # API和WebSocket服务
      api.ts            # 后端API调用
      websocket.ts      # WebSocket连接管理
    store/              # Zustand状态管理
      index.ts          # 全局状态
    types/              # TypeScript类型定义
      index.ts          # 所有类型定义
    App.tsx             # 主应用程序
    main.tsx            # 应用入口
  vite.config.ts        # Vite配置
  tailwind.config.ts    # Tailwind CSS配置
  tsconfig.json         # TypeScript配置
  package.json          # 项目依赖
  index.html            # HTML模板
```

## 技术栈

- **React 18** - UI 框架
- **TypeScript** - 类型安全
- **TailwindCSS** - 样式系统
- **Recharts** - 图表库（柱状图、折线图、饼图等）
- **D3** - 高级数据可视化
- **Zustand** - 轻量级状态管理
- **Axios** - HTTP 客户端
- **Vite** - 高速构建工具

## 功能特性

### 1. Overview（成本总览）
- 📊 实时成本卡片（今日/周/月）
- 📈 成本趋势折线图
- ⏱️ 实时成本计数器（WebSocket 推送）
- 🎯 关键指标统计
- 📉 浪费模式排行图表

### 2. Heatmap（Token 热力图）
- 🔥 时间 × 调用 Token 热力图
- 🎨 颜色深浅表示 Token 总量
- 📋 点击展开详情面板
- 📊 Token 组成饼图（SystemPrompt/工具/历史/用户消息）
- 🚨 浪费警告提示
- ⏰ 日期范围过滤

### 3. WasteRank（浪费排行）
- 🏆 按浪费成本排序
- 📊 浪费模式对比图
- 🔍 点击选择查看详情
- 💡 智能优化建议
- 📈 浪费趋势分析

### 4. Suggestions（优化建议）
- 💰 按月度节省排序
- 🎯 包含 Prompt/工具/Cache 三类建议
- 📋 Monaco Editor 渲染 Diff
- 📋 一键复制 Diff 到剪贴板
- ✅ 标记已应用/已忽略
- 📊 应用效果跟踪

### 5. Budget（预算配置）
- 💵 日周月三级预算配置
- 📊 预算使用进度条
- ⚠️ 多级告警机制
- 🔧 实时编辑配置
- 📈 预算消耗预测

## 环境变量

在项目根目录创建 `.env` 文件：

```env
VITE_API_URL=http://localhost:8000/api
VITE_WS_URL=ws://localhost:8000
```

## 与后端集成

### 后端 API 端点（26个）

#### 数据收集 (3个)
- `POST /api/requests` - 收集请求
- `POST /api/usage` - 收集使用数据
- `POST /api/tool-calls` - 收集工具调用

#### Token 拆解 (2个)
- `POST /api/breakdown` - 执行 Token 拆解
- `GET /api/breakdown/{callId}` - 获取拆解结果

#### 浪费检测 (2个)
- `GET /api/waste-alerts` - 获取浪费警告
- `POST /api/waste-alerts/{id}/acknowledge` - 标记为已处理

#### 优化建议 (3个)
- `GET /api/optimization-suggestions` - 获取建议列表
- `POST /api/optimization-suggestions/{id}/apply` - 应用建议
- `POST /api/optimization-suggestions/{id}/ignore` - 忽略建议

#### 预算管理 (3个)
- `GET /api/budget/status` - 获取预算状态
- `GET /api/budget/config` - 获取配置
- `POST /api/budget/config` - 更新配置
- `GET /api/budget/alerts` - 获取告警

#### Dashboard (5个)
- `GET /api/dashboard/overview` - 总览数据
- `GET /api/dashboard/heatmap` - 热力图数据
- `GET /api/dashboard/waste-ranking` - 浪费排行
- `GET /api/dashboard/suggestions-status` - 建议状态
- `GET /api/dashboard/cost-forecast` - 成本预测

#### WebSocket
- `WS /ws/realtime/{agentId}` - 实时数据推送

## 实时数据协议

WebSocket 消息格式：

```json
{
  "type": "call|alert|metric|suggestion",
  "payload": {
    // 根据 type 变化
  },
  "timestamp": "2026-03-20T10:30:00Z"
}
```

### call 事件
```json
{
  "type": "call",
  "payload": {
    "id": "call-123",
    "model": "claude-3-sonnet",
    "cost": 0.0015,
    "tokens": 500
  }
}
```

### alert 事件
```json
{
  "type": "alert",
  "payload": {
    "type": "W001",
    "severity": "high",
    "message": "工具Schema过载"
  }
}
```

### metric 事件
```json
{
  "type": "metric",
  "payload": {
    "type": "cost_update",
    "costs": {
      "today": 10.50,
      "week": 75.30,
      "month": 320.10
    }
  }
}
```

## 组件规范

所有组件遵循以下规范：
- ✅ 组件代码 ≤ 200 行
- ✅ 完整的 TypeScript 类型注解
- ✅ 使用 TailwindCSS 进行样式
- ✅ 无副作用，完全受控
- ✅ 导出明确的接口类型

## 常见问题

### Q: 如何连接后端？
A: 在后端启动后，确保 `.env` 中的 `VITE_API_URL` 和 `VITE_WS_URL` 正确指向后端地址

### Q: 如何自定义样式？
A: 修改 `tailwind.config.ts` 中的 theme 配置，或直接使用 TailwindCSS 类名

### Q: 如何添加新页面？
A:
1. 在 `src/pages/` 创建新组件
2. 在 `App.tsx` 的 `navItems` 中添加导航项
3. 在 `renderPage()` 中添加路由逻辑

### Q: 如何实现新的数据可视化？
A: 使用 Recharts（简单图表）或 D3（复杂可视化），示例见 Overview 的成本趋势图

## 调试

### 启用详细日志
```javascript
// 在 main.tsx 中添加
if (import.meta.env.DEV) {
  console.log('[Dev Mode] 调试信息已启用')
}
```

### 性能分析
使用浏览器 DevTools 的 Performance 标签页分析关键路径

### 网络监控
在 Network 标签页查看 API 和 WebSocket 连接

## 部署

### 构建优化
```bash
# 分析包大小
npm install -D @vitejs/plugin-visualization
```

### 部署到生产环境
```bash
npm run build
# dist/ 目录可部署到任何静态文件服务器
```

## 许可证

MIT
