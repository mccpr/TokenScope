import React, { useEffect, useState } from 'react'
import { apiService } from '@/services/api'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Cell } from 'recharts'
import type { WasteAlert } from '@/types'

interface WasteRankItem {
  type: string
  count: number
  totalTokens: number
  totalCostWasted: number
  avgSeverity: string
}

export const WasteRank: React.FC = () => {
  const [ranking, setRanking] = useState<WasteRankItem[]>([])
  const [loading, setLoading] = useState(false)
  const [selectedType, setSelectedType] = useState<string | null>(null)

  useEffect(() => {
    loadWasteRanking()
  }, [])

  const loadWasteRanking = async () => {
    try {
      setLoading(true)
      const data = await apiService.getDashboardWasteRanking()
      setRanking(data)
    } catch (error) {
      console.error('加载浪费排行失败:', error)
    } finally {
      setLoading(false)
    }
  }

  const WASTE_DESCRIPTIONS: Record<string, { title: string; description: string; color: string }> = {
    W001: {
      title: '工具Schema过载',
      description: '工具描述占Token总数的50%以上，可通过精简工具描述和参数优化',
      color: 'from-red-500 to-red-600',
    },
    W002: {
      title: '重复上下文未缓存',
      description: '相同的SystemPrompt被多次发送而未使用缓存，可通过启用prompt缓存优化',
      color: 'from-yellow-500 to-yellow-600',
    },
    W003: {
      title: '历史对话膨胀',
      description: '历史对话占Token总数的40%以上，可通过对话压缩或摘要优化',
      color: 'from-orange-500 to-orange-600',
    },
    W004: {
      title: '模型大材小用',
      description: '使用了高成本的模型执行简单任务，可降级到更小的模型',
      color: 'from-blue-500 to-blue-600',
    },
    W005: {
      title: '工具结果冗余',
      description: '工具返回的结果超过5000字符，可通过精简结果或流式处理优化',
      color: 'from-purple-500 to-purple-600',
    },
  }

  const selectedTypeInfo = selectedType ? WASTE_DESCRIPTIONS[selectedType] : null

  const chartData = ranking
    .sort((a, b) => b.totalCostWasted - a.totalCostWasted)
    .map((item) => ({
      type: item.type,
      cost: item.totalCostWasted,
      tokens: item.totalTokens,
      count: item.count,
    }))

  const getWasteColor = (idx: number): string => {
    const colors = ['#ff4d4f', '#faad14', '#ff7700', '#1890ff', '#722ed1']
    return colors[idx % colors.length]
  }

  return (
    <div className="space-y-6">
      {/* 排行图表 */}
      <div className="bg-white rounded-lg shadow-md p-6 border border-neutral-200">
        <h2 className="text-lg font-bold text-neutral-900 mb-4">浪费成本排行</h2>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="type" />
            <YAxis yAxisId="left" label={{ value: '浪费成本($)', angle: -90, position: 'insideLeft' }} />
            <YAxis yAxisId="right" orientation="right" label={{ value: '浪费Token数', angle: 90, position: 'insideRight' }} />
            <Tooltip
              contentStyle={{ backgroundColor: '#fff', border: '1px solid #ddd' }}
              formatter={(value: any, name: string) => {
                if (name === '浪费Token数') return value.toLocaleString()
                return `$${value.toFixed(3)}`
              }}
            />
            <Legend />
            <Bar yAxisId="left" dataKey="cost" fill="#ff4d4f" name="浪费成本($)">
              {chartData.map((_, idx) => (
                <Cell key={`cell-${idx}`} fill={getWasteColor(idx)} />
              ))}
            </Bar>
            <Bar yAxisId="right" dataKey="tokens" fill="#1890ff" name="浪费Token数" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* 排行列表 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <div className="bg-white rounded-lg shadow-md border border-neutral-200 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-neutral-100 border-b border-neutral-200">
                  <tr>
                    <th className="px-4 py-3 text-left font-semibold text-neutral-900">排名</th>
                    <th className="px-4 py-3 text-left font-semibold text-neutral-900">浪费模式</th>
                    <th className="px-4 py-3 text-right font-semibold text-neutral-900">检测次数</th>
                    <th className="px-4 py-3 text-right font-semibold text-neutral-900">浪费Token</th>
                    <th className="px-4 py-3 text-right font-semibold text-neutral-900">浪费成本</th>
                  </tr>
                </thead>
                <tbody>
                  {ranking
                    .sort((a, b) => b.totalCostWasted - a.totalCostWasted)
                    .map((item, idx) => {
                      const info = WASTE_DESCRIPTIONS[item.type]
                      return (
                        <tr
                          key={item.type}
                          onClick={() => setSelectedType(item.type)}
                          className={`border-b border-neutral-200 cursor-pointer hover:bg-neutral-50 transition ${
                            selectedType === item.type ? 'bg-blue-50' : ''
                          }`}
                        >
                          <td className="px-4 py-3">
                            <span className="font-bold text-lg text-neutral-900">{idx + 1}</span>
                          </td>
                          <td className="px-4 py-3">
                            <div>
                              <p className="font-mono text-xs font-bold text-primary">{item.type}</p>
                              <p className="text-neutral-600 text-xs">{info?.title}</p>
                            </div>
                          </td>
                          <td className="px-4 py-3 text-right">
                            <span className="font-semibold text-neutral-900">{item.count}</span>
                          </td>
                          <td className="px-4 py-3 text-right">
                            <span className="font-semibold text-neutral-900">{item.totalTokens.toLocaleString()}</span>
                          </td>
                          <td className="px-4 py-3 text-right">
                            <span className="font-bold text-danger">${item.totalCostWasted.toFixed(3)}</span>
                          </td>
                        </tr>
                      )
                    })}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* 详情面板 */}
        <div>
          {selectedTypeInfo && selectedType && (
            <div className="bg-white rounded-lg shadow-md border border-neutral-200 overflow-hidden sticky top-6">
              <div className={`bg-gradient-to-r ${selectedTypeInfo.color} text-white p-4`}>
                <p className="text-xs opacity-90">浪费模式详情</p>
                <p className="text-lg font-bold mt-2">{selectedType}</p>
              </div>

              <div className="p-4 space-y-4">
                <div>
                  <p className="text-sm font-semibold text-neutral-900 mb-1">{selectedTypeInfo.title}</p>
                  <p className="text-sm text-neutral-700">{selectedTypeInfo.description}</p>
                </div>

                <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3">
                  <p className="text-xs font-bold text-warning mb-2">💡 优化建议</p>
                  <ul className="text-xs text-neutral-700 space-y-1 list-disc list-inside">
                    {selectedType === 'W001' && (
                      <>
                        <li>简化工具描述</li>
                        <li>只添加必要的参数</li>
                        <li>移除不常用的工具</li>
                      </>
                    )}
                    {selectedType === 'W002' && (
                      <>
                        <li>启用 Prompt 缓存</li>
                        <li>合并相似的输入</li>
                        <li>检查缓存配置</li>
                      </>
                    )}
                    {selectedType === 'W003' && (
                      <>
                        <li>定期清理历史对话</li>
                        <li>使用对话摘要</li>
                        <li>只保留必要的上下文</li>
                      </>
                    )}
                    {selectedType === 'W004' && (
                      <>
                        <li>改用更小的模型</li>
                        <li>分离简单和复杂任务</li>
                        <li>使用路由策略</li>
                      </>
                    )}
                    {selectedType === 'W005' && (
                      <>
                        <li>限制工具返回大小</li>
                        <li>使用分页或分页结果</li>
                        <li>只返回必要的字段</li>
                      </>
                    )}
                  </ul>
                </div>

                <button
                  onClick={() => {
                    const stats = ranking.find((r) => r.type === selectedType)
                    if (stats) {
                      const savings = stats.totalCostWasted * 0.3 // 估计可节省30%
                      alert(
                        `优化此模式可潜在节省：$${savings.toFixed(3)}/月\n浪费Token占比可减少：约40%`,
                      )
                    }
                  }}
                  className="w-full px-4 py-2 bg-primary text-white rounded-lg font-medium hover:opacity-90 transition"
                >
                  查看优化建议
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
