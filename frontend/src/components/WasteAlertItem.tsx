import React, { useState, useEffect } from 'react'
import { ChevronDown } from 'lucide-react'
import type { WasteAlert } from '@/types'

interface WasteAlertItemProps {
  alert: WasteAlert
  onAcknowledge?: (id: string) => void
}

const WASTE_TYPES: Record<string, { title: string; color: string }> = {
  W001: { title: '工具Schema过载', color: 'bg-red-50 border-red-200' },
  W002: { title: '重复上下文未缓存', color: 'bg-yellow-50 border-yellow-200' },
  W003: { title: '历史对话膨胀', color: 'bg-orange-50 border-orange-200' },
  W004: { title: '模型大材小用', color: 'bg-blue-50 border-blue-200' },
  W005: { title: '工具结果冗余', color: 'bg-purple-50 border-purple-200' },
}

const SEVERITY_COLORS = {
  low: 'text-neutral-600 bg-neutral-100',
  medium: 'text-warning bg-yellow-50 border border-warning',
  high: 'text-danger bg-red-50 border border-danger',
}

export const WasteAlertItem: React.FC<WasteAlertItemProps> = ({ alert, onAcknowledge }) => {
  const [expanded, setExpanded] = useState(false)
  const wasteInfo = WASTE_TYPES[alert.type] || { title: 'Unknown', color: 'bg-gray-50' }

  return (
    <div className={`border rounded-lg p-4 transition ${wasteInfo.color}`}>
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-2">
            <span className="font-mono text-xs font-bold text-neutral-600">{alert.type}</span>
            <h4 className="font-semibold text-neutral-900">{wasteInfo.title}</h4>
            <span className={`text-xs px-2 py-1 rounded-full font-medium ${SEVERITY_COLORS[alert.severity]}`}>
              {alert.severity === 'low' ? '低' : alert.severity === 'medium' ? '中' : '高'}
            </span>
          </div>
          <p className="text-neutral-700 text-sm mb-2">{alert.message}</p>
          <p className="text-neutral-600 text-xs">
            可节省 Token: <span className="font-bold text-neutral-900">{alert.estimatedWasteTokens}</span>
          </p>
        </div>
        <button
          onClick={() => setExpanded(!expanded)}
          className="text-neutral-600 hover:text-neutral-900 transition"
        >
          <ChevronDown className={`w-5 h-5 transition ${expanded ? 'rotate-180' : ''}`} />
        </button>
      </div>

      {expanded && (
        <div className="mt-4 pt-4 border-t border-neutral-300">
          <button
            onClick={() => onAcknowledge?.(alert.id)}
            className="text-xs px-3 py-1 rounded bg-neutral-200 hover:bg-neutral-300 text-neutral-800 transition"
          >
            标记已处理
          </button>
        </div>
      )}
    </div>
  )
}
