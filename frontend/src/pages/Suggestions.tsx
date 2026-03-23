import React, { useEffect, useState } from 'react'
import { useStore } from '@/store'
import { apiService } from '@/services/api'
import { SuggestionCard } from '@/components/SuggestionCard'
import type { OptimizationSuggestion } from '@/types'
import { Copy, CheckCircle } from 'lucide-react'

export const Suggestions: React.FC = () => {
  const { suggestions, setSuggestions, updateSuggestion } = useStore()
  const [filter, setFilter] = useState<'all' | 'pending' | 'applied' | 'ignored'>('all')
  const [sortBy, setSortBy] = useState<'savings' | 'tokens' | 'date'>('savings')
  const [loading, setLoading] = useState(false)
  const [copied, setCopied] = useState<string | null>(null)

  useEffect(() => {
    loadSuggestions()
  }, [])

  const loadSuggestions = async () => {
    try {
      setLoading(true)
      const data = await apiService.getSuggestions(100)
      setSuggestions(data)
    } catch (error) {
      console.error('加载建议失败:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleApply = async (id: string) => {
    try {
      await apiService.applySuggestion(id)
      updateSuggestion(id, 'applied')
    } catch (error) {
      console.error('应用建议失败:', error)
    }
  }

  const handleIgnore = async (id: string) => {
    try {
      await apiService.ignoreSuggestion(id)
      updateSuggestion(id, 'ignored')
    } catch (error) {
      console.error('忽略建议失败:', error)
    }
  }

  const handleCopyDiff = (diff: string, id: string) => {
    navigator.clipboard.writeText(diff)
    setCopied(id)
    setTimeout(() => setCopied(null), 2000)
  }

  const filtered = suggestions.filter((s) => {
    if (filter === 'all') return true
    return s.status === filter
  })

  const sorted = [...filtered].sort((a, b) => {
    if (sortBy === 'savings') return b.monthlyMonetarySavings - a.monthlyMonetarySavings
    if (sortBy === 'tokens') return b.potentialSavings - a.potentialSavings
    return new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
  })

  const stats = {
    total: suggestions.length,
    pending: suggestions.filter((s) => s.status === 'pending').length,
    applied: suggestions.filter((s) => s.status === 'applied').length,
    ignored: suggestions.filter((s) => s.status === 'ignored').length,
    totalSavings: suggestions
      .filter((s) => s.status === 'applied')
      .reduce((sum, s) => sum + s.monthlyMonetarySavings, 0),
  }

  return (
    <div className="space-y-6">
      {/* 统计摘要 */}
      <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
        <div className="bg-white rounded-lg shadow-md p-4 border border-neutral-200">
          <p className="text-neutral-600 text-xs mb-1">总建议数</p>
          <p className="text-2xl font-bold text-neutral-900">{stats.total}</p>
        </div>
        <div className="bg-white rounded-lg shadow-md p-4 border border-neutral-200">
          <p className="text-neutral-600 text-xs mb-1">待处理</p>
          <p className="text-2xl font-bold text-warning">{stats.pending}</p>
        </div>
        <div className="bg-white rounded-lg shadow-md p-4 border border-neutral-200">
          <p className="text-neutral-600 text-xs mb-1">已应用</p>
          <p className="text-2xl font-bold text-success">{stats.applied}</p>
        </div>
        <div className="bg-white rounded-lg shadow-md p-4 border border-neutral-200">
          <p className="text-neutral-600 text-xs mb-1">已忽略</p>
          <p className="text-2xl font-bold text-neutral-500">{stats.ignored}</p>
        </div>
        <div className="bg-success rounded-lg shadow-md p-4 text-white">
          <p className="opacity-90 text-xs mb-1">月度节省</p>
          <p className="text-2xl font-bold">${stats.totalSavings.toFixed(2)}</p>
        </div>
      </div>

      {/* 控制面板 */}
      <div className="bg-white rounded-lg shadow-md p-4 border border-neutral-200 flex flex-wrap gap-3 items-center">
        <div className="flex gap-2">
          <button
            onClick={() => setFilter('all')}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition ${
              filter === 'all'
                ? 'bg-primary text-white'
                : 'bg-neutral-200 text-neutral-900 hover:bg-neutral-300'
            }`}
          >
            全部 ({stats.total})
          </button>
          <button
            onClick={() => setFilter('pending')}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition ${
              filter === 'pending'
                ? 'bg-warning text-white'
                : 'bg-neutral-200 text-neutral-900 hover:bg-neutral-300'
            }`}
          >
            待处理 ({stats.pending})
          </button>
          <button
            onClick={() => setFilter('applied')}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition ${
              filter === 'applied'
                ? 'bg-success text-white'
                : 'bg-neutral-200 text-neutral-900 hover:bg-neutral-300'
            }`}
          >
            已应用 ({stats.applied})
          </button>
        </div>

        <div className="border-l border-neutral-300 pl-3">
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as any)}
            className="px-3 py-1.5 border border-neutral-300 rounded-lg text-xs font-medium focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="savings">按月度节省排序</option>
            <option value="tokens">按潜在Token排序</option>
            <option value="date">按创建时间排序</option>
          </select>
        </div>

        <button
          onClick={loadSuggestions}
          disabled={loading}
          className="ml-auto px-3 py-1.5 bg-primary text-white rounded-lg text-xs font-medium hover:opacity-90 transition disabled:opacity-50"
        >
          {loading ? '加载中...' : '刷新'}
        </button>
      </div>

      {/* 建议列表 */}
      {sorted.length === 0 ? (
        <div className="bg-neutral-100 rounded-lg p-12 text-center">
          <CheckCircle className="w-12 h-12 mx-auto text-success mb-3" />
          <p className="text-neutral-600 font-medium">没有找到建议</p>
          <p className="text-neutral-500 text-sm mt-1">继续监控，我们会实时生成优化建议</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {sorted.map((suggestion) => (
            <SuggestionCard
              key={suggestion.id}
              suggestion={suggestion}
              onApply={handleApply}
              onIgnore={handleIgnore}
              onCopyDiff={(diff) => handleCopyDiff(diff, suggestion.id)}
            />
          ))}
        </div>
      )}

      {/* 底部提示 */}
      {sorted.length > 0 && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <p className="text-sm text-neutral-700">
            💡 每条建议都包含了具体的 Diff，你可以直接复制并应用到生产代码中。系统会自动跟踪已应用建议的效果。
          </p>
        </div>
      )}
    </div>
  )
}
