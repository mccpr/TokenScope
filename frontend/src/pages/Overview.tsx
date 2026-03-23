import React, { useEffect, useState } from 'react'
import { useStore } from '@/store'
import { apiService } from '@/services/api'
import { wsService } from '@/services/websocket'
import { CostCard } from '@/components/CostCard'
import { CostTrend } from '@/components/CostTrend'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'
import { AlertCircle, TrendingUp } from 'lucide-react'

export const Overview: React.FC = () => {
  const { costs, setCosts, setLoading, setError } = useStore()
  const [todayCallCount, setTodayCallCount] = useState(0)
  const [averageCostPerCall, setAverageCostPerCall] = useState(0)
  const [topWastes, setTopWastes] = useState<any[]>([])
  const [suggestionsApplied, setSuggestionsApplied] = useState(0)
  const [estimatedSavings, setEstimatedSavings] = useState(0)
  const [realTimeCost, setRealTimeCost] = useState(0)

  useEffect(() => {
    loadDashboardData()
    setupWebSocket()
  }, [])

  const loadDashboardData = async () => {
    try {
      setLoading(true)
      const data = await apiService.getDashboardOverview()
      setCosts(data.costs)
      setTodayCallCount(data.todayCallCount)
      setAverageCostPerCall(data.todayAverageCostPerCall)
      setTopWastes(data.topWastePatterns)
      setSuggestionsApplied(data.suggestionsAppliedToday)
      setEstimatedSavings(data.estimatedMonthlySavings)
    } catch (error) {
      setError('加载数据失败')
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  const setupWebSocket = async () => {
    try {
      await wsService.connect()
      wsService.on('call', (data) => {
        setRealTimeCost((prev) => prev + data.cost)
      })
      wsService.on('metric', (data) => {
        if (data.type === 'cost_update') {
          setCosts(data.payload)
        }
      })
    } catch (error) {
      console.warn('WebSocket 连接失败，使用轮询模式')
      setInterval(loadDashboardData, 30000)
    }
  }

  const wasteChartData = topWastes.map((w) => ({
    name: w.type,
    count: w.count,
    tokens: w.totalTokens,
  }))

  return (
    <div className="space-y-6">
      {/* 成本卡片 */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <CostCard
          title="今日成本"
          value={costs.today}
          change={costs.todayChange}
          timeRange="与昨日对比"
        />
        <CostCard
          title="本周成本"
          value={costs.week}
          change={costs.weekChange}
          timeRange="与上周对比"
        />
        <CostCard
          title="本月成本"
          value={costs.month}
          change={costs.monthChange}
          timeRange="与上月对比"
        />
      </div>

      {/* 实时成本计数器 */}
      <div className="bg-gradient-to-r from-primary to-opacity-80 rounded-lg shadow-md p-6 text-white">
        <p className="text-sm opacity-90 mb-2">实时成本计数器</p>
        <div className="text-4xl font-bold">
          ${realTimeCost.toFixed(4)}
          <span className="text-sm ml-2 opacity-75">（本次会话）</span>
        </div>
      </div>

      {/* 统计指标 */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-lg shadow-md p-4 border border-neutral-200">
          <p className="text-neutral-600 text-sm mb-2">今日调用次数</p>
          <p className="text-2xl font-bold text-neutral-900">{todayCallCount}</p>
        </div>
        <div className="bg-white rounded-lg shadow-md p-4 border border-neutral-200">
          <p className="text-neutral-600 text-sm mb-2">平均调用成本</p>
          <p className="text-2xl font-bold text-neutral-900">${averageCostPerCall.toFixed(6)}</p>
        </div>
        <div className="bg-white rounded-lg shadow-md p-4 border border-neutral-200">
          <p className="text-neutral-600 text-sm mb-2">今日已应用建议</p>
          <p className="text-2xl font-bold text-success">{suggestionsApplied}</p>
        </div>
        <div className="bg-white rounded-lg shadow-md p-4 border border-neutral-200">
          <p className="text-neutral-600 text-sm mb-2">估计月度节省</p>
          <p className="text-2xl font-bold text-primary">${estimatedSavings.toFixed(2)}</p>
        </div>
      </div>

      {/* 浪费模式排行 */}
      {wasteChartData.length > 0 && (
        <div className="bg-white rounded-lg shadow-md p-6 border border-neutral-200">
          <h2 className="text-lg font-bold text-neutral-900 mb-4">浪费模式排行</h2>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={wasteChartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis yAxisId="left" />
              <YAxis yAxisId="right" orientation="right" />
              <Tooltip />
              <Legend />
              <Bar yAxisId="left" dataKey="count" fill="#0066cc" name="检测次数" />
              <Bar yAxisId="right" dataKey="tokens" fill="#ff7700" name="浪费Token数" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* 优化建议提示 */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-primary flex-shrink-0 mt-0.5" />
        <div>
          <p className="font-semibold text-neutral-900 text-sm">优化建议已生成</p>
          <p className="text-neutral-700 text-sm mt-1">
            我们为您生成了 {suggestionsApplied} 条优化建议，可在"建议"页面查看并应用。
          </p>
        </div>
      </div>
    </div>
  )
}
