import React, { useEffect, useState } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'

interface CostTrendProps {
  data: Array<{
    timestamp: string
    cost: number
    inputTokens: number
    outputTokens: number
  }>
  timeUnit?: 'hour' | 'day' | 'week'
}

export const CostTrend: React.FC<CostTrendProps> = ({ data, timeUnit = 'day' }) => {
  const [chartData, setChartData] = useState(data)

  useEffect(() => {
    setChartData(
      data.map((item) => ({
        ...item,
        timestamp: formatTime(item.timestamp, timeUnit),
      })),
    )
  }, [data, timeUnit])

  return (
    <div className="bg-white rounded-lg shadow-md p-6 border border-neutral-200">
      <h2 className="text-lg font-bold text-neutral-900 mb-4">成本趋势</h2>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="timestamp" />
          <YAxis />
          <Tooltip
            contentStyle={{ backgroundColor: '#fff', border: '1px solid #ddd', borderRadius: '4px' }}
            formatter={(value: any) => `$${value.toFixed(4)}`}
          />
          <Legend />
          <Line type="monotone" dataKey="cost" stroke="#0066cc" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

function formatTime(timestamp: string, unit: string): string {
  const date = new Date(timestamp)
  if (unit === 'hour') {
    return date.getHours() + ':00'
  } else if (unit === 'day') {
    return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
  } else {
    return `Week ${Math.floor((date.getDate() - 1) / 7 + 1)}`
  }
}
