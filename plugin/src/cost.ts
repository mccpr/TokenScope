/**
 * TokenScope Cost Calculator
 * 本地成本估算，基于官方价格清单
 * 注意：这是估算值，实际计费以后端为准
 */

interface TokenCounts {
  inputTokens: number;
  outputTokens: number;
  cacheReadTokens: number;
  cacheWriteTokens: number;
}

interface ModelPricing {
  inputTokens: number; // 美元 per 1M tokens
  outputTokens: number; // 美元 per 1M tokens
  cacheReadTokens: number; // 美元 per 1M tokens (通常是 input 的 10%)
  cacheWriteTokens: number; // 美元 per 1M tokens (通常是 input 的 25%)
}

export class CostCalculator {
  private prices: Record<string, ModelPricing> = {
    // Anthropic Claude 模型
    'claude-3-5-sonnet-20241022': {
      inputTokens: 3.0,
      outputTokens: 15.0,
      cacheReadTokens: 0.3,
      cacheWriteTokens: 0.75,
    },
    'claude-3-opus-20250219': {
      inputTokens: 15.0,
      outputTokens: 75.0,
      cacheReadTokens: 1.5,
      cacheWriteTokens: 3.75,
    },
    'claude-3-sonnet-20240229': {
      inputTokens: 3.0,
      outputTokens: 15.0,
      cacheReadTokens: 0.3,
      cacheWriteTokens: 0.75,
    },
    'claude-3-haiku-20240307': {
      inputTokens: 0.8,
      outputTokens: 4.0,
      cacheReadTokens: 0.08,
      cacheWriteTokens: 0.2,
    },
    // Google Gemini 模型
    'gemini-2.0-pro': {
      inputTokens: 2.5,
      outputTokens: 10.0,
      cacheReadTokens: 0.25,
      cacheWriteTokens: 0.625,
    },
    'gemini-1.5-pro': {
      inputTokens: 1.25,
      outputTokens: 5.0,
      cacheReadTokens: 0.125,
      cacheWriteTokens: 0.3125,
    },
    'gemini-1.5-flash': {
      inputTokens: 0.075,
      outputTokens: 0.3,
      cacheReadTokens: 0.0075,
      cacheWriteTokens: 0.01875,
    },
    // OpenAI GPT 模型
    'gpt-4-turbo': {
      inputTokens: 10.0,
      outputTokens: 30.0,
      cacheReadTokens: 1.0,
      cacheWriteTokens: 2.5,
    },
    'gpt-4o': {
      inputTokens: 5.0,
      outputTokens: 15.0,
      cacheReadTokens: 0.5,
      cacheWriteTokens: 1.25,
    },
    'gpt-4o-mini': {
      inputTokens: 0.15,
      outputTokens: 0.6,
      cacheReadTokens: 0.015,
      cacheWriteTokens: 0.0375,
    },
  };

  /**
   * 计算单次调用的成本（美元）
   * @param model 模型名称
   * @param tokens Token 计数
   * @returns 成本（美元）
   */
  calculate(model: string, tokens: TokenCounts): number {
    const pricing = this.getPricing(model);
    if (!pricing) {
      console.warn(`[TokenScope] Unknown model: ${model}, cost estimation skipped`);
      return 0;
    }

    const cost =
      (tokens.inputTokens * pricing.inputTokens) / 1000000 +
      (tokens.outputTokens * pricing.outputTokens) / 1000000 +
      (tokens.cacheReadTokens * pricing.cacheReadTokens) / 1000000 +
      (tokens.cacheWriteTokens * pricing.cacheWriteTokens) / 1000000;

    return parseFloat(cost.toFixed(6)); // 保留 6 位小数
  }

  /**
   * 获取模型的价格信息
   * @param model 模型名称或前缀
   * @returns 价格信息，如果不存在则返回 null
   */
  private getPricing(model: string): ModelPricing | null {
    // 精确匹配
    if (this.prices[model]) {
      return this.prices[model];
    }

    // 前缀匹配（例如 claude-3-sonnet 匹配 claude-3-sonnet-20240229）
    for (const [modelName, pricing] of Object.entries(this.prices)) {
      if (modelName.startsWith(model) || model.startsWith(modelName)) {
        return pricing;
      }
    }

    return null;
  }

  /**
   * 获取所有支持的模型列表
   */
  getSupportedModels(): string[] {
    return Object.keys(this.prices);
  }

  /**
   * 估算月成本（基于平均每日成本）
   * @param dailyTokens 每日平均 Token 数
   * @param model 模型名称
   * @param inputOutputRatio 输入/输出 Token 比率，默认 60:40
   * @returns 月成本（美元）
   */
  estimateMonthlyByTokens(
    dailyTokens: number,
    model: string,
    inputOutputRatio: number = 0.6
  ): number {
    const pricing = this.getPricing(model);
    if (!pricing) {
      return 0;
    }

    const inputTokens = dailyTokens * inputOutputRatio;
    const outputTokens = dailyTokens * (1 - inputOutputRatio);

    const dailyCost =
      (inputTokens * pricing.inputTokens) / 1000000 +
      (outputTokens * pricing.outputTokens) / 1000000;

    const monthlyCost = dailyCost * 30; // 假设 30 天
    return parseFloat(monthlyCost.toFixed(2));
  }

  /**
   * 获取模型间的成本对比（相对于 Haiku 的倍数）
   */
  getModelCostComparison(): Record<string, number> {
    const haikuPricing = this.getPricing('claude-3-haiku-20240307');
    if (!haikuPricing) {
      return {};
    }

    const haikuInputCost = haikuPricing.inputTokens;
    const comparison: Record<string, number> = {};

    for (const [model, pricing] of Object.entries(this.prices)) {
      const ratio = pricing.inputTokens / haikuInputCost;
      comparison[model] = parseFloat(ratio.toFixed(1));
    }

    return comparison;
  }
}

/**
 * 导出单例实例，供全局使用
 */
export const costCalculator = new CostCalculator();
