import React, { useEffect, useState } from 'react'
import { useStore } from '@/store'
import { apiService } from '@/services/api'
import { BudgetAlertItem } from '@/components/BudgetAlertItem'
import type { BudgetConfig, BudgetAlert } from '@/types'
import { AlertCircle, CheckCircle, XCircle } from 'lucide-react'

export const Budget: React.FC = () => {
  const { budgetConfig, setBudgetConfig, loading, setLoading, setError } = useStore()
  const [alerts, setAlerts] = useState<BudgetAlert[]>([])
  const [isEditing, setIsEditing] = useState(false)
  const [formData, setFormData] = useState<Partial<BudgetConfig>>({})
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    loadBudgetData()
  }, [])

  const loadBudgetData = async () => {
    try {
      setLoading(true)
      const [config, alerts] = await Promise.all([apiService.getBudgetConfig(), apiService.getBudgetAlerts()])
      setBudgetConfig(config)
      setAlerts(alerts)
      setFormData(config)
    } catch (error) {
      setError('加载预算数据失败')
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  const handleSave = async () => {
    try {
      setSaving(true)
      await apiService.updateBudgetConfig(formData)
      setBudgetConfig({ ...budgetConfig!, ...formData })
      setIsEditing(false)
    } catch (error) {
      setError('更新预算配置失败')
      console.error(error)
    } finally {
      setSaving(false)
    }
  }

  const handleInputChange = (field: keyof BudgetConfig, value: any) => {
    setFormData((prev) => ({
      ...prev,
      [field]: field === 'currency' ? value : parseFloat(value),
    }))
  }

  if (loading || !budgetConfig) {
    return <div className="text-center py-12 text-neutral-600">加载中...</div>
  }

  const currentStatus = alerts[0]
  const dailyUsageRatio = currentStatus?.percentageUsed || 0

  return (
    <div className="space-y-6">
      {/* 当前预算状态 */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white rounded-lg shadow-md p-6 border border-neutral-200">
          <div className="flex items-center justify-between mb-4">
            <p className="font-semibold text-neutral-900">日预算</p>
            <p className="text-2xl font-bold text-neutral-900">${budgetConfig.dailyBudget.toFixed(2)}</p>
          </div>
          <div className="bg-neutral-200 rounded-full h-2 overflow-hidden mb-2">
            <div
              className={`h-full transition-all ${
                dailyUsageRatio > 100
                  ? 'bg-danger'
                  : dailyUsageRatio > 80
                    ? 'bg-warning'
                    : 'bg-success'
              }`}
              style={{ width: `${Math.min(dailyUsageRatio, 100)}%` }}
            />
          </div>
          <p className="text-xs text-neutral-600 text-right">{dailyUsageRatio.toFixed(1)}% 已使用</p>
        </div>

        <div className="bg-white rounded-lg shadow-md p-6 border border-neutral-200">
          <div className="flex items-center justify-between mb-4">
            <p className="font-semibold text-neutral-900">周预算</p>
            <p className="text-2xl font-bold text-neutral-900">${budgetConfig.weeklyBudget.toFixed(2)}</p>
          </div>
          <div className="text-xs text-neutral-600">
            <p>每日平均: ${(budgetConfig.weeklyBudget / 7).toFixed(2)}</p>
            <p className="mt-2">预计月支出: ${(budgetConfig.weeklyBudget * 4.3).toFixed(2)}</p>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-md p-6 border border-neutral-200">
          <div className="flex items-center justify-between mb-4">
            <p className="font-semibold text-neutral-900">月预算</p>
            <p className="text-2xl font-bold text-neutral-900">${budgetConfig.monthlyBudget.toFixed(2)}</p>
          </div>
          <div className="text-xs text-neutral-600">
            <p>每日平均: ${(budgetConfig.monthlyBudget / 30).toFixed(2)}</p>
            <p className="mt-2">当前币种: {budgetConfig.currency}</p>
          </div>
        </div>
      </div>

      {/* 预算告警 */}
      {alerts.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-lg font-bold text-neutral-900">预算告警</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {alerts.map((alert) => (
              <BudgetAlertItem key={alert.id} alert={alert} />
            ))}
          </div>
        </div>
      )}

      {/* 配置编辑 */}
      <div className="bg-white rounded-lg shadow-md p-6 border border-neutral-200">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold text-neutral-900">预算配置</h2>
          <button
            onClick={() => {
              setIsEditing(!isEditing)
              setFormData(budgetConfig)
            }}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition ${
              isEditing
                ? 'bg-neutral-200 text-neutral-900 hover:bg-neutral-300'
                : 'bg-primary text-white hover:opacity-90'
            }`}
          >
            {isEditing ? '取消编辑' : '编辑配置'}
          </button>
        </div>

        {isEditing ? (
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-neutral-900 mb-2">日预算 ($)</label>
                <input
                  type="number"
                  value={formData.dailyBudget || 0}
                  onChange={(e) => handleInputChange('dailyBudget', e.target.value)}
                  step="0.01"
                  className="w-full px-4 py-2 border border-neutral-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-neutral-900 mb-2">周预算 ($)</label>
                <input
                  type="number"
                  value={formData.weeklyBudget || 0}
                  onChange={(e) => handleInputChange('weeklyBudget', e.target.value)}
                  step="0.01"
                  className="w-full px-4 py-2 border border-neutral-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-neutral-900 mb-2">月预算 ($)</label>
                <input
                  type="number"
                  value={formData.monthlyBudget || 0}
                  onChange={(e) => handleInputChange('monthlyBudget', e.target.value)}
                  step="0.01"
                  className="w-full px-4 py-2 border border-neutral-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-neutral-900 mb-2">告警阈值 (%)</label>
                <input
                  type="number"
                  value={formData.alertThreshold || 80}
                  onChange={(e) => handleInputChange('alertThreshold', e.target.value)}
                  step="1"
                  min="1"
                  max="100"
                  className="w-full px-4 py-2 border border-neutral-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                />
                <p className="text-xs text-neutral-600 mt-1">当预算使用率达到此百分比时触发告警</p>
              </div>
            </div>

            <div className="flex gap-2 pt-4">
              <button
                onClick={handleSave}
                disabled={saving}
                className="flex-1 px-4 py-2 bg-success text-white rounded-lg font-medium hover:opacity-90 transition disabled:opacity-50"
              >
                {saving ? '保存中...' : '保存配置'}
              </button>
              <button
                onClick={() => setIsEditing(false)}
                className="flex-1 px-4 py-2 bg-neutral-200 text-neutral-900 rounded-lg font-medium hover:bg-neutral-300 transition"
              >
                取消
              </button>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div className="bg-neutral-100 rounded-lg p-4">
              <p className="text-neutral-600 mb-1">日预算</p>
              <p className="text-xl font-bold text-neutral-900">${budgetConfig.dailyBudget.toFixed(2)}</p>
            </div>
            <div className="bg-neutral-100 rounded-lg p-4">
              <p className="text-neutral-600 mb-1">周预算</p>
              <p className="text-xl font-bold text-neutral-900">${budgetConfig.weeklyBudget.toFixed(2)}</p>
            </div>
            <div className="bg-neutral-100 rounded-lg p-4">
              <p className="text-neutral-600 mb-1">月预算</p>
              <p className="text-xl font-bold text-neutral-900">${budgetConfig.monthlyBudget.toFixed(2)}</p>
            </div>
          </div>
        )}
      </div>

      {/* 提示信息 */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 flex gap-3">
        <AlertCircle className="w-5 h-5 text-primary flex-shrink-0 mt-0.5" />
        <div className="text-sm">
          <p className="font-semibold text-neutral-900">预算配置提示</p>
          <ul className="text-neutral-700 mt-2 space-y-1 text-xs list-disc list-inside">
            <li>建议根据平均使用成本合理设置预算</li>
            <li>告警阈值推荐设置为 80%，并配合 Telegram/企业微信通知</li>
            <li>所有预算限制均为软限制，超出时会触发告警但不会停止服务</li>
            <li>预算重置时间：日(每日 00:00 UTC)、周(每周一 00:00 UTC)、月(每月 1 日 00:00 UTC)</li>
          </ul>
        </div>
      </div>
    </div>
  )
}
