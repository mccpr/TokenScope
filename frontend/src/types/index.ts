// 成本数据类型
export interface CostMetric {
  today: number
  week: number
  month: number
  todayChange: number
  weekChange: number
  monthChange: number
}

// Token 拆解结果
export interface TokenBreakdown {
  systemPrompt: number
  toolSchema: number
  history: number
  userMessage: number
  total: number
  systemPromptPct: number
  toolSchemaPct: number
  historyPct: number
  userMessagePct: number
}

// 单条 LLM 调用记录
export interface LLMCallRecord {
  id: string
  timestamp: string
  model: string
  inputTokens: number
  outputTokens: number
  totalTokens: number
  cost: number
  breakdown?: TokenBreakdown
  wastes: WasteAlert[]
}

// 浪费警告
export interface WasteAlert {
  id: string
  type: 'W001' | 'W002' | 'W003' | 'W004' | 'W005'
  message: string
  severity: 'low' | 'medium' | 'high'
  estimatedWasteTokens: number
}

// 优化建议
export interface OptimizationSuggestion {
  id: string
  type: string
  title: string
  description: string
  problemTokens: number
  potentialSavings: number
  monthlyMonetarySavings: number
  diffContent: string
  status: 'pending' | 'applied' | 'ignored'
  createdAt: string
}

// 预算配置
export interface BudgetConfig {
  dailyBudget: number
  weeklyBudget: number
  monthlyBudget: number
  alertThreshold: number
  currency: 'USD' | 'CNY' | 'EUR'
}

// 预算告警
export interface BudgetAlert {
  id: string
  type: 'daily' | 'weekly' | 'monthly'
  currentCost: number
  budget: number
  percentageUsed: number
  createdAt: string
}

// Dashboard 数据
export interface DashboardData {
  costs: CostMetric
  todayCallCount: number
  todayAverageCostPerCall: number
  topWastePatterns: Array<{
    type: string
    count: number
    totalTokens: number
  }>
  suggestionsAppliedToday: number
  estimatedMonthlySavings: number
}

// API 响应格式
export interface ApiResponse<T> {
  code: number
  message: string
  data: T
  timestamp: string
}

// WebSocket 消息
export interface WebSocketMessage {
  type: 'call' | 'alert' | 'metric' | 'suggestion'
  payload: any
  timestamp: string
}
