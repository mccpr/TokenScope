import React, { useEffect, useState } from 'react'
import { useStore } from '@/store'
import { apiService } from '@/services/api'
import { TokenPie } from '@/components/TokenPie'
import type { LLMCallRecord } from '@/types'
import { ChevronRight, ZoomIn } from 'lucide-react'

export const Heatmap: React.FC = () => {
  const { selectedCallId, setSelectedCallId } = useStore()
  const [calls, setCalls] = useState<LLMCallRecord[]>([])
  const [selectedDetail, setSelectedDetail] = useState<LLMCallRecord | null>(null)
  const [startDate, setStartDate] = useState(() => {
    const d = new Date()
    d.setDate(d.getDate() - 7)
    return d.toISOString().split('T')[0]
  })
  const [endDate, setEndDate] = useState(new Date().toISOString().split('T')[0])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    loadHeatmapData()
  }, [startDate, endDate])

  const loadHeatmapData = async () => {
    try {
      setLoading(true)
      const data = await apiService.getDashboardHeatmap(startDate, endDate)
      setCalls(data)
    } catch (error) {
      console.error('加载热力图数据失败:', error)
    } finally {
      setLoading(false)
    }
  }

  const maxTokens = Math.max(...calls.map((c) => c.totalTokens), 1)

  const getHeatmapColor = (tokens: number): string => {
    const ratio = tokens / maxTokens
    if (ratio > 0.8) return 'bg-red-500 text-white'
    if (ratio > 0.6) return 'bg-orange-400 text-white'
    if (ratio > 0.4) return 'bg-yellow-400 text-white'
    if (ratio > 0.2) return 'bg-blue-300 text-white'
    return 'bg-neutral-200 text-neutral-900'
  }

  const sortedCalls = [...calls].sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime())

  return (
    <div className="space-y-6">
      {/* 日期选择 */}
      <div className="bg-white rounded-lg shadow-md p-4 border border-neutral-200 flex gap-4 items-end">
        <div>
          <label className="block text-sm font-medium text-neutral-900 mb-1">开始日期</label>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="px-3 py-2 border border-neutral-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-neutral-900 mb-1">结束日期</label>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="px-3 py-2 border border-neutral-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary"
          />
        </div>
        <button
          onClick={loadHeatmapData}
          className="px-4 py-2 bg-primary text-white rounded-lg text-sm font-medium hover:opacity-90 transition"
        >
          查询
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* 热力图 (左侧) */}
        <div className="lg:col-span-2">
          <div className="bg-white rounded-lg shadow-md p-6 border border-neutral-200">
            <h2 className="text-lg font-bold text-neutral-900 mb-4">Token 热力图</h2>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {sortedCalls.map((call, idx) => (
                <div
                  key={call.id}
                  onClick={() => {
                    setSelectedCallId(call.id)
                    setSelectedDetail(call)
                  }}
                  className={`p-3 rounded-lg cursor-pointer transition hover:shadow-md ${getHeatmapColor(
                    call.totalTokens,
                  )} ${selectedCallId === call.id ? 'ring-2 ring-primary' : ''}`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex-1">
                      <p className="text-xs font-mono opacity-75">#{calls.length - idx}</p>
                      <p className="text-sm font-bold">{call.model}</p>
                      <p className="text-xs opacity-75">{new Date(call.timestamp).toLocaleTimeString('zh-CN')}</p>
                    </div>
                    <div className="text-right">
                      <p className="text-base font-bold">{call.totalTokens}</p>
                      <p className="text-xs opacity-75">${call.cost.toFixed(6)}</p>
                    </div>
                    <ChevronRight className="w-4 h-4 ml-2" />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* 详情面板 (右侧) */}
        <div>
          {selectedDetail && (
            <div className="bg-white rounded-lg shadow-md border border-neutral-200 overflow-hidden sticky top-6">
              <div className="bg-primary text-white p-4">
                <p className="text-sm font-medium opacity-90">{selectedDetail.model}</p>
                <p className="text-2xl font-bold mt-2">{selectedDetail.totalTokens}</p>
              </div>

              <div className="p-4 space-y-4">
                <div>
                  <p className="text-xs text-neutral-600 mb-1">成本</p>
                  <p className="text-lg font-bold text-neutral-900">${selectedDetail.cost.toFixed(6)}</p>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="bg-neutral-100 rounded p-2">
                    <p className="text-neutral-600 mb-1">输入</p>
                    <p className="font-bold text-neutral-900">{selectedDetail.inputTokens}</p>
                  </div>
                  <div className="bg-neutral-100 rounded p-2">
                    <p className="text-neutral-600 mb-1">输出</p>
                    <p className="font-bold text-neutral-900">{selectedDetail.outputTokens}</p>
                  </div>
                </div>

                <div className="border-t border-neutral-200 pt-4">
                  <p className="text-xs text-neutral-600 mb-2 font-medium">时间</p>
                  <p className="text-sm text-neutral-900 font-mono">{new Date(selectedDetail.timestamp).toLocaleString('zh-CN')}</p>
                </div>

                {/* 浪费警告 */}
                {selectedDetail.wastes && selectedDetail.wastes.length > 0 && (
                  <div className="border-t border-neutral-200 pt-4">
                    <p className="text-xs text-danger font-bold mb-2">🚨 {selectedDetail.wastes.length} 个浪费警告</p>
                    <div className="space-y-1">
                      {selectedDetail.wastes.map((w) => (
                        <p key={w.id} className="text-xs text-neutral-700">
                          <span className="text-danger font-bold">{w.type}</span> - {w.message}
                        </p>
                      ))}
                    </div>
                  </div>
                )}

                {/* Token 饼图 */}
                {selectedDetail.breakdown && (
                  <div className="border-t border-neutral-200 pt-4 -mx-4 px-4">
                    <TokenPie breakdown={selectedDetail.breakdown} />
                  </div>
                )}
              </div>
            </div>
          )}
          {!selectedDetail && (
            <div className="bg-neutral-100 rounded-lg p-8 text-center text-neutral-500">
              <ZoomIn className="w-12 h-12 mx-auto mb-3 opacity-50" />
              <p className="text-sm">点击左侧热力图查看详情</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
