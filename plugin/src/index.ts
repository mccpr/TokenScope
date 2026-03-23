/**
 * TokenScope Plugin - OpenClaw 集成
 * 负责在 Plugin Hook 节点采集 Token 消耗数据
 * 所有 Hook 回调均为异步，采用 fire-and-forget 模式，不阻塞主流程
 */

import { OpenClawPluginAPI } from '@openclaw/plugin-sdk';
import { Collector } from './collector';
import { CostCalculator } from './cost';

interface PluginConfig {
  backendUrl: string;
  apiKey: string;
  flushInterval: number; // 后端推送间隔(ms)
  enableLocalCost: boolean;
}

export class TokenScopePlugin {
  private collector: Collector;
  private costCalculator: CostCalculator;
  private config: PluginConfig;
  private flushTimer: NodeJS.Timeout | null = null;

  constructor(config: PluginConfig) {
    this.config = {
      backendUrl: config.backendUrl || 'http://localhost:8000',
      apiKey: config.apiKey || '',
      flushInterval: config.flushInterval || 5000,
      enableLocalCost: config.enableLocalCost !== false,
    };

    this.collector = new Collector(this.config.backendUrl, this.config.apiKey);
    this.costCalculator = new CostCalculator();
  }

  /**
   * 注册所有 Hook 到 OpenClaw 运行时
   * 注意：所有 Hook 回调返回 Promise，不能 await，使用 fire-and-forget 模式
   */
  register(api: OpenClawPluginAPI): void {
    console.log('[TokenScope] Registering hooks...');

    /**
     * Hook: llm_input
     * 时机：LLM 调用前，已准备好 system_prompt + tools + history + user_message
     * 是先记录请求快照，用于后续的 Token 拆解
     */
    api.hooks.on('llm_input', async (ctx) => {
      // 异步执行，不等待响应
      this.handleLlmInput(ctx).catch((err) => {
        console.error('[TokenScope] Error in llm_input hook:', err);
      });
    });

    /**
     * Hook: afterTurn
     * 时机：LLM 调用完毕，API 返回了 usage 统计
     * 补充 Token 数据、计算成本、记录性能指标
     */
    api.hooks.on('afterTurn', async (ctx) => {
      this.handleAfterTurn(ctx).catch((err) => {
        console.error('[TokenScope] Error in afterTurn hook:', err);
      });
    });

    /**
     * Hook: after_tool_call
     * 时机：工具调用完毕，有了返回结果
     * 追踪工具级别的消耗（输出大小、耗时）
     */
    api.hooks.on('after_tool_call', async (ctx) => {
      this.handleAfterToolCall(ctx).catch((err) => {
        console.error('[TokenScope] Error in after_tool_call hook:', err);
      });
    });

    /**
     * Hook: onShutdown
     * 时机：Agent 运行结束
     * 确保所有缓冲数据были已推送到后端
     */
    api.hooks.once('shutdown', async () => {
      await this.handleShutdown();
    });

    console.log('[TokenScope] Hooks registered successfully');
  }

  /**
   * 处理 llm_input Hook：记录请求快照
   */
  private async handleLlmInput(ctx: any): Promise<void> {
    const { runId, toolCallId, model, systemPrompt, tools, history, userMessage } = ctx;

    await this.collector.captureRequest({
      runId,
      toolCallId: toolCallId || null,
      model,
      systemPrompt: systemPrompt || '',
      tools: tools || [],
      history: history || [],
      userMessage: userMessage || '',
      timestamp: Date.now(),
      channel: ctx.channel || 'unknown',
      agentId: ctx.agentId || 'unknown',
    });
  }

  /**
   * 处理 afterTurn Hook：补充 Token 和成本数据
   */
  private async handleAfterTurn(ctx: any): Promise<void> {
    const { runId, model, usage, durationMs } = ctx;

    if (!usage) {
      console.warn('[TokenScope] Missing usage data in afterTurn');
      return;
    }

    // 本地计算成本
    const cost = this.config.enableLocalCost
      ? this.costCalculator.calculate(model, {
          inputTokens: usage.input_tokens || 0,
          outputTokens: usage.output_tokens || 0,
          cacheReadTokens: usage.cache_read_input_tokens || 0,
          cacheWriteTokens: usage.cache_creation_input_tokens || 0,
        })
      : 0;

    await this.collector.captureUsage({
      runId,
      model,
      inputTokens: usage.input_tokens || 0,
      outputTokens: usage.output_tokens || 0,
      cacheReadTokens: usage.cache_read_input_tokens || 0,
      cacheWriteTokens: usage.cache_creation_input_tokens || 0,
      durationMs: durationMs || 0,
      estimatedCost: cost,
    });
  }

  /**
   * 处理 after_tool_call Hook：追踪工具调用
   */
  private async handleAfterToolCall(ctx: any): Promise<void> {
    const { runId, toolCallId, toolName, result, durationMs } = ctx;

    const outputSize = result ? JSON.stringify(result).length : 0;

    await this.collector.captureToolCall({
      runId,
      toolCallId: toolCallId || null,
      toolName,
      outputSize,
      durationMs: durationMs || 0,
    });
  }

  /**
   * 处理 shutdown：清理资源并推送剩余数据
   */
  private async handleShutdown(): Promise<void> {
    console.log('[TokenScope] Shutting down...');

    if (this.flushTimer) {
      clearInterval(this.flushTimer);
      this.flushTimer = null;
    }

    // 推送缓冲中的所有数据
    await this.collector.flush();
    console.log('[TokenScope] Shutdown complete');
  }

  /**
   * 启动后台推送任务
   * 以固定间隔将缓冲的数据推送到后端
   */
  startFlushTimer(): void {
    this.flushTimer = setInterval(() => {
      this.collector.flush().catch((err) => {
        console.error('[TokenScope] Error flushing data:', err);
      });
    }, this.config.flushInterval);
  }

  /**
   * 停止后台推送任务
   */
  stopFlushTimer(): void {
    if (this.flushTimer) {
      clearInterval(this.flushTimer);
      this.flushTimer = null;
    }
  }
}

/**
 * 导出工厂函数，供 OpenClaw 的 Plugin 加载器调用
 */
export default function createTokenScopePlugin(config?: Partial<PluginConfig>) {
  const plugin = new TokenScopePlugin(config as PluginConfig);
  return {
    name: 'tokenscope',
    version: '1.0.0',
    register: (api: OpenClawPluginAPI) => {
      plugin.register(api);
      plugin.startFlushTimer();
    },
  };
}
