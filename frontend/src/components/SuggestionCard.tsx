import React from 'react'
import { Copy, CheckCircle, Trash2 } from 'lucide-react'
import type { OptimizationSuggestion } from '@/types'

interface SuggestionCardProps {
  suggestion: OptimizationSuggestion
  onApply?: (id: string) => void
  onIgnore?: (id: string) => void
  onCopyDiff?: (diff: string) => void
}

const SUGGESTION_COLORS: Record<string, string> = {
  prompt_simplification: 'border-blue-200 bg-blue-50',
  tool_schema_simplification: 'border-green-200 bg-green-50',
  cache_annotation: 'border-purple-200 bg-purple-50',
}

export const SuggestionCard: React.FC<SuggestionCardProps> = ({
  suggestion,
  onApply,
  onIgnore,
  onCopyDiff,
}) => {
  const isApplied = suggestion.status === 'applied'
  const isIgnored = suggestion.status === 'ignored'
  const colorClass = SUGGESTION_COLORS[suggestion.type] || 'border-neutral-200 bg-neutral-50'

  return (
    <div className={`border rounded-lg p-5 transition ${colorClass} ${isApplied ? 'opacity-60' : ''}`}>
      {isApplied && (
        <div className="absolute top-4 right-4">
          <CheckCircle className="w-5 h-5 text-success" />
        </div>
      )}

      <div className="mb-3">
        <h3 className="font-bold text-neutral-900 text-base mb-1">{suggestion.title}</h3>
        <p className="text-neutral-700 text-sm">{suggestion.description}</p>
      </div>

      <div className="grid grid-cols-3 gap-3 mb-4 text-center">
        <div className="bg-white rounded p-2">
          <p className="text-xs text-neutral-600 mb-1">问题Token</p>
          <p className="font-bold text-lg text-neutral-900">{suggestion.problemTokens}</p>
        </div>
        <div className="bg-white rounded p-2">
          <p className="text-xs text-neutral-600 mb-1">机制节省</p>
          <p className="font-bold text-lg text-success">{suggestion.potentialSavings}</p>
        </div>
        <div className="bg-white rounded p-2">
          <p className="text-xs text-neutral-600 mb-1">月节省</p>
          <p className="font-bold text-lg text-success">${suggestion.monthlyMonetarySavings.toFixed(3)}</p>
        </div>
      </div>

      {/* Diff Preview (Monaco Editor would go here) */}
      <div className="bg-neutral-900 text-neutral-100 rounded p-3 font-mono text-xs mb-4 max-h-40 overflow-y-auto">
        <pre>{suggestion.diffContent.slice(0, 300)}...</pre>
      </div>

      <div className="flex gap-2">
        <button
          onClick={() => onCopyDiff?.(suggestion.diffContent)}
          className={`flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded text-sm font-medium transition ${
            isApplied || isIgnored
              ? 'bg-neutral-200 text-neutral-500 cursor-not-allowed'
              : 'bg-neutral-200 hover:bg-neutral-300 text-neutral-900'
          }`}
          disabled={isApplied || isIgnored}
        >
          <Copy className="w-4 h-4" />
          复制 Diff
        </button>
        <button
          onClick={() => onApply?.(suggestion.id)}
          className={`flex-1 px-3 py-2 rounded text-sm font-medium transition ${
            isApplied
              ? 'bg-success text-white'
              : isIgnored
                ? 'bg-neutral-200 text-neutral-500 cursor-not-allowed'
                : 'bg-primary hover:bg-opacity-90 text-white'
          }`}
          disabled={isIgnored}
        >
          {isApplied ? '已应用' : '应用'}
        </button>
        <button
          onClick={() => onIgnore?.(suggestion.id)}
          className={`flex items-center justify-center px-3 py-2 rounded text-sm font-medium transition ${
            isIgnored
              ? 'bg-neutral-200 text-neutral-500'
              : 'bg-neutral-200 hover:bg-neutral-300 text-neutral-900'
          }`}
          disabled={isApplied}
        >
          <Trash2 className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}
