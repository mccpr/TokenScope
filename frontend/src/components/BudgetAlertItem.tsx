import React, { useEffect, useState } from 'react'
import { AlertCircle, CheckCircle } from 'lucide-react'
import type { BudgetAlert } from '@/types'

interface BudgetAlertItemProps {
  alert: BudgetAlert
}

export const BudgetAlertItem: React.FC<BudgetAlertItemProps> = ({ alert }) => {
  const isExceeded = alert.percentageUsed > 100
  const isWarn = alert.percentageUsed > 80

  const getStatusColor = () => {
    if (isExceeded) return 'bg-danger text-white border-danger'
    if (isWarn) return 'bg-warning text-white border-warning'
    return 'bg-success text-white border-success'
  }

  const getProgressColor = () => {
    if (isExceeded) return 'bg-danger'
    if (isWarn) return 'bg-warning'
    return 'bg-success'
  }

  const getLabel = () => {
    if (isExceeded) return '已超出预算'
    if (isWarn) return '接近预算限额'
    return '预算充足'
  }

  const typeLabel = {
    daily: '今日',
    weekly: '本周',
    monthly: '本月',
  }[alert.type]

  return (
    <div className={`border rounded-lg p-4 ${isExceeded ? 'border-danger bg-red-50' : isWarn ? 'border-warning bg-yellow-50' : 'border-success bg-green-50'}`}>
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          {isExceeded ? (
            <AlertCircle className="w-5 h-5 text-danger" />
          ) : (
            <CheckCircle className="w-5 h-5 text-success" />
          )}
          <div>
            <p className="font-semibold text-neutral-900">{typeLabel}预算</p>
            <p className="text-xs text-neutral-600 mt-1">
              已支出 ${alert.currentCost.toFixed(2)} / ${alert.budget.toFixed(2)} 预算
            </p>
          </div>
        </div>
        <div className={`px-3 py-1 rounded-full text-xs font-bold border ${getStatusColor()}`}>
          {getLabel()}
        </div>
      </div>

      <div className="w-full bg-neutral-200 rounded-full h-2 overflow-hidden">
        <div
          className={`h-full ${getProgressColor()} transition-all`}
          style={{ width: `${Math.min(alert.percentageUsed, 100)}%` }}
        />
      </div>

      <p className="text-xs text-neutral-600 mt-2 text-right">
        使用率: <span className="font-bold text-neutral-900">{alert.percentageUsed.toFixed(1)}%</span>
      </p>
    </div>
  )
}
