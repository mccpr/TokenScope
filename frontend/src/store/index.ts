import { create } from 'zustand'
import type { CostMetric, LLMCallRecord, OptimizationSuggestion, BudgetConfig, WasteAlert } from '@/types'

interface StoreState {
  // 成本数据
  costs: CostMetric
  setCosts: (costs: CostMetric) => void

  // LLM 调用记录
  calls: LLMCallRecord[]
  addCall: (call: LLMCallRecord) => void
  setCalls: (calls: LLMCallRecord[]) => void

  // 优化建议
  suggestions: OptimizationSuggestion[]
  setSuggestions: (suggestions: OptimizationSuggestion[]) => void
  updateSuggestion: (id: string, status: string) => void

  // 浪费警告
  wasteAlerts: WasteAlert[]
  addWasteAlert: (alert: WasteAlert) => void
  setWasteAlerts: (alerts: WasteAlert[]) => void

  // 预算配置
  budgetConfig: BudgetConfig | null
  setBudgetConfig: (config: BudgetConfig) => void

  // UI 状态
  selectedCallId: string | null
  setSelectedCallId: (id: string | null) => void

  selectedSuggestionId: string | null
  setSelectedSuggestionId: (id: string | null) => void

  loading: boolean
  setLoading: (loading: boolean) => void

  error: string | null
  setError: (error: string | null) => void
}

export const useStore = create<StoreState>((set) => ({
  // 初始状态
  costs: {
    today: 0,
    week: 0,
    month: 0,
    todayChange: 0,
    weekChange: 0,
    monthChange: 0,
  },
  setCosts: (costs) => set({ costs }),

  calls: [],
  addCall: (call) => set((state) => ({ calls: [call, ...state.calls].slice(0, 1000) })),
  setCalls: (calls) => set({ calls }),

  suggestions: [],
  setSuggestions: (suggestions) => set({ suggestions }),
  updateSuggestion: (id, status) =>
    set((state) => ({
      suggestions: state.suggestions.map((s) => (s.id === id ? { ...s, status: status as any } : s)),
    })),

  wasteAlerts: [],
  addWasteAlert: (alert) => set((state) => ({ wasteAlerts: [alert, ...state.wasteAlerts].slice(0, 500) })),
  setWasteAlerts: (alerts) => set({ wasteAlerts: alerts }),

  budgetConfig: null,
  setBudgetConfig: (config) => set({ budgetConfig: config }),

  selectedCallId: null,
  setSelectedCallId: (id) => set({ selectedCallId: id }),

  selectedSuggestionId: null,
  setSelectedSuggestionId: (id) => set({ selectedSuggestionId: id }),

  loading: false,
  setLoading: (loading) => set({ loading }),

  error: null,
  setError: (error) => set({ error }),
}))
