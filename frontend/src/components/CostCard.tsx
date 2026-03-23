import React from 'react'
import { TrendingUp, TrendingDown } from 'lucide-react'

interface CostCardProps {
  title: string
  value: number
  change: number
  currency?: string
  timeRange?: string
}

export const CostCard: React.FC<CostCardProps> = ({
  title,
  value,
  change,
  currency = '$',
  timeRange = '',
}) => {
  const isPositive = change >= 0
  const changeText = `${isPositive ? '+' : ''}${change.toFixed(2)}%`

  return (
    <div className="bg-white rounded-lg shadow-md p-6 border border-neutral-200 hover:shadow-lg transition">
      <div className="flex justify-between items-start mb-4">
        <div>
          <p className="text-neutral-600 text-sm font-medium">{title}</p>
          {timeRange && <p className="text-neutral-500 text-xs mt-1">{timeRange}</p>}
        </div>
        {isPositive ? (
          <TrendingDown className="w-5 h-5 text-success" /> // 向下表示成本减少
        ) : (
          <TrendingUp className="w-5 h-5 text-danger" /> // 向上表示成本增加
        )}
      </div>
      <div className="flex items-end gap-3">
        <div className="text-3xl font-bold text-neutral-900">
          {currency}
          {value.toFixed(2)}
        </div>
        <div
          className={`text-sm font-semibold ${isPositive ? 'text-success' : 'text-danger'}`}
        >
          {changeText}
        </div>
      </div>
    </div>
  )
}
