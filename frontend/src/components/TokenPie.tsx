import React from 'react'
import { PieChart, Pie, Cell, Legend, Tooltip, ResponsiveContainer } from 'recharts'
import type { TokenBreakdown } from '@/types'

interface TokenPieProps {
  breakdown: TokenBreakdown
}

const COLORS = {
  systemPrompt: '#1890ff',
  toolSchema: '#ff4d4f',
  history: '#faad14',
  userMessage: '#52c41a',
}

export const TokenPie: React.FC<TokenPieProps> = ({ breakdown }) => {
  const data = [
    { name: 'SystemPrompt', value: breakdown.systemPromptPct, tokens: breakdown.systemPrompt },
    { name: '工具Schema', value: breakdown.toolSchemaPct, tokens: breakdown.toolSchema },
    { name: '历史对话', value: breakdown.historyPct, tokens: breakdown.history },
    { name: '用户消息', value: breakdown.userMessagePct, tokens: breakdown.userMessage },
  ]

  const CustomLabel = (props: any) => {
    const { cx, cy, midAngle, innerRadius, outerRadius, percent } = props
    const radius = innerRadius + (outerRadius - innerRadius) * 0.5
    const x = cx + radius * Math.cos((-midAngle * Math.PI) / 180)
    const y = cy + radius * Math.sin((-midAngle * Math.PI) / 180)

    if (percent < 0.05) return null

    return (
      <text
        x={x}
        y={y}
        fill="white"
        textAnchor={x > cx ? 'start' : 'end'}
        dominantBaseline="central"
        fontSize="12"
        fontWeight="bold"
      >
        {`${(percent * 100).toFixed(0)}%`}
      </text>
    )
  }

  return (
    <div className="bg-white rounded-lg shadow-md p-6 border border-neutral-200">
      <h3 className="text-lg font-bold text-neutral-900 mb-4">Token 组成</h3>
      <ResponsiveContainer width="100%" height={250}>
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            labelLine={false}
            label={<CustomLabel />}
            outerRadius={80}
            fill="#8884d8"
            dataKey="value"
          >
            {data.map((item, index) => (
              <Cell key={`cell-${index}`} fill={Object.values(COLORS)[index]} />
            ))}
          </Pie>
          <Tooltip formatter={(value: any) => `${value.toFixed(1)}%`} />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
      <div className="grid grid-cols-2 gap-4 mt-4 text-sm">
        {data.map((item, idx) => (
          <div key={item.name} className="flex items-center gap-2">
            <div
              className="w-3 h-3 rounded-full"
              style={{ backgroundColor: Object.values(COLORS)[idx] }}
            />
            <span className="text-neutral-600">
              {item.name}: {item.tokens}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
