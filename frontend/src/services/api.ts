import axios, { AxiosInstance } from 'axios'
import type { ApiResponse, LLMCallRecord, OptimizationSuggestion, BudgetConfig, BudgetAlert, DashboardData } from '@/types'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

class ApiService {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 10000,
      headers: {
        'Content-Type': 'application/json',
      },
    })
  }

  // Dashboard
  async getDashboardOverview(): Promise<DashboardData> {
    const res = await this.client.get<ApiResponse<DashboardData>>('/dashboard/overview')
    return res.data.data
  }

  async getDashboardHeatmap(startDate: string, endDate: string): Promise<LLMCallRecord[]> {
    const res = await this.client.get<ApiResponse<LLMCallRecord[]>>('/dashboard/heatmap', {
      params: { startDate, endDate },
    })
    return res.data.data
  }

  async getDashboardWasteRanking(): Promise<any[]> {
    const res = await this.client.get<ApiResponse<any[]>>('/dashboard/waste-ranking')
    return res.data.data
  }

  // Breakdown
  async getBreakdownResult(callId: string): Promise<any> {
    const res = await this.client.get(`/breakdown/${callId}`)
    return res.data.data
  }

  // Waste Alerts
  async getWasteAlerts(): Promise<any[]> {
    const res = await this.client.get('/waste-alerts')
    return res.data.data
  }

  async acknowledgeAlert(alertId: string): Promise<void> {
    await this.client.post(`/waste-alerts/${alertId}/acknowledge`)
  }

  // Optimization Suggestions
  async getSuggestions(limit: number = 20, offset: number = 0): Promise<OptimizationSuggestion[]> {
    const res = await this.client.get<ApiResponse<OptimizationSuggestion[]>>('/optimization-suggestions', {
      params: { limit, offset },
    })
    return res.data.data
  }

  async applySuggestion(suggestionId: string): Promise<void> {
    await this.client.post(`/optimization-suggestions/${suggestionId}/apply`)
  }

  async ignoreSuggestion(suggestionId: string): Promise<void> {
    await this.client.post(`/optimization-suggestions/${suggestionId}/ignore`)
  }

  // Budget
  async getBudgetStatus(): Promise<any> {
    const res = await this.client.get('/budget/status')
    return res.data.data
  }

  async getBudgetConfig(): Promise<BudgetConfig> {
    const res = await this.client.get<ApiResponse<BudgetConfig>>('/budget/config')
    return res.data.data
  }

  async updateBudgetConfig(config: Partial<BudgetConfig>): Promise<void> {
    await this.client.post('/budget/config', config)
  }

  async getBudgetAlerts(): Promise<BudgetAlert[]> {
    const res = await this.client.get<ApiResponse<BudgetAlert[]>>('/budget/alerts')
    return res.data.data
  }

  // Requests collection
  async collectRequest(data: any): Promise<void> {
    await this.client.post('/requests', data)
  }

  async collectUsage(data: any): Promise<void> {
    await this.client.post('/usage', data)
  }

  async collectToolCalls(data: any): Promise<void> {
    await this.client.post('/tool-calls', data)
  }
}

export const apiService = new ApiService()
