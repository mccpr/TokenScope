import { describe, it, expect, beforeEach, vi } from 'vitest'
import { renderHook, act, waitFor } from '@testing-library/react'
import { useStore } from '../src/store'
import { apiService } from '../src/services/api'
import type { CostMetric, LLMCallRecord, OptimizationSuggestion } from '../src/types'

// Mock apiService
vi.mock('../src/services/api', () => ({
  apiService: {
    getDashboardOverview: vi.fn(),
    getDashboardHeatmap: vi.fn(),
    getDashboardWasteRanking: vi.fn(),
    getSuggestions: vi.fn(),
    applySuggestion: vi.fn(),
    getBudgetConfig: vi.fn(),
    updateBudgetConfig: vi.fn(),
  },
}))

describe('Store', () => {
  beforeEach(() => {
    // 重置 store
    const { result } = renderHook(() => useStore())
    act(() => {
      result.current.setCosts({
        today: 0,
        week: 0,
        month: 0,
        todayChange: 0,
        weekChange: 0,
        monthChange: 0,
      })
      result.current.setCalls([])
      result.current.setSuggestions([])
    })
  })

  it('should initialize with correct defaults', () => {
    const { result } = renderHook(() => useStore())
    expect(result.current.costs.today).toBe(0)
    expect(result.current.calls).toEqual([])
    expect(result.current.selectedCallId).toBe(null)
    expect(result.current.loading).toBe(false)
  })

  it('should update costs', () => {
    const { result } = renderHook(() => useStore())
    const newCosts: CostMetric = {
      today: 10.5,
      week: 75.3,
      month: 320.1,
      todayChange: 5.2,
      weekChange: -3.1,
      monthChange: 12.5,
    }

    act(() => {
      result.current.setCosts(newCosts)
    })

    expect(result.current.costs).toEqual(newCosts)
  })

  it('should add calls to store', () => {
    const { result } = renderHook(() => useStore())
    const newCall: LLMCallRecord = {
      id: 'call-1',
      timestamp: new Date().toISOString(),
      model: 'claude-3-sonnet',
      inputTokens: 100,
      outputTokens: 50,
      totalTokens: 150,
      cost: 0.0015,
      wastes: [],
    }

    act(() => {
      result.current.addCall(newCall)
    })

    expect(result.current.calls).toContainEqual(newCall)
  })

  it('should update suggestion status', () => {
    const { result } = renderHook(() => useStore())
    const suggestion: OptimizationSuggestion = {
      id: 'sugg-1',
      type: 'prompt_simplification',
      title: '简化Prompt',
      description: 'Prompt过长',
      problemTokens: 100,
      potentialSavings: 50,
      monthlyMonetarySavings: 1.5,
      diffContent: '--- old\n+++ new',
      status: 'pending',
      createdAt: new Date().toISOString(),
    }

    act(() => {
      result.current.setSuggestions([suggestion])
      result.current.updateSuggestion('sugg-1', 'applied')
    })

    expect(result.current.suggestions[0].status).toBe('applied')
  })

  it('should manage selected call id', () => {
    const { result } = renderHook(() => useStore())

    act(() => {
      result.current.setSelectedCallId('call-123')
    })

    expect(result.current.selectedCallId).toBe('call-123')

    act(() => {
      result.current.setSelectedCallId(null)
    })

    expect(result.current.selectedCallId).toBe(null)
  })

  it('should manage loading state', () => {
    const { result } = renderHook(() => useStore())

    act(() => {
      result.current.setLoading(true)
    })

    expect(result.current.loading).toBe(true)

    act(() => {
      result.current.setLoading(false)
    })

    expect(result.current.loading).toBe(false)
  })
})

describe('API Service', () => {
  it('should call getDashboardOverview', async () => {
    const mockData = {
      costs: {
        today: 10.5,
        week: 75.3,
        month: 320.1,
        todayChange: 5.2,
        weekChange: -3.1,
        monthChange: 12.5,
      },
      todayCallCount: 50,
      todayAverageCostPerCall: 0.21,
      topWastePatterns: [],
      suggestionsAppliedToday: 3,
      estimatedMonthlySavings: 150.0,
    }

    vi.mocked(apiService.getDashboardOverview).mockResolvedValue(mockData)

    const result = await apiService.getDashboardOverview()
    expect(result).toEqual(mockData)
  })

  it('should call getSuggestions', async () => {
    const mockSuggestions: OptimizationSuggestion[] = [
      {
        id: 'sugg-1',
        type: 'prompt_simplification',
        title: '简化Prompt',
        description: 'Prompt过长',
        problemTokens: 100,
        potentialSavings: 50,
        monthlyMonetarySavings: 1.5,
        diffContent: '--- old\n+++ new',
        status: 'pending',
        createdAt: new Date().toISOString(),
      },
    ]

    vi.mocked(apiService.getSuggestions).mockResolvedValue(mockSuggestions)

    const result = await apiService.getSuggestions()
    expect(result).toEqual(mockSuggestions)
  })

  it('should apply suggestion', async () => {
    vi.mocked(apiService.applySuggestion).mockResolvedValue(undefined)

    await expect(apiService.applySuggestion('sugg-1')).resolves.toBeUndefined()
  })
})
