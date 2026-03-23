/**
 * TokenScope Collector
 * 负责采集 Token 消耗数据并缓冲到后端
 * 采用 fire-and-forget 模式，不阻塞主流程
 */

interface RequestSnapshot {
  runId: string;
  toolCallId: string | null;
  model: string;
  systemPrompt: string;
  tools: any[];
  history: any[];
  userMessage: string;
  timestamp: number;
  channel: string;
  agentId: string;
}

interface UsageData {
  runId: string;
  model: string;
  inputTokens: number;
  outputTokens: number;
  cacheReadTokens: number;
  cacheWriteTokens: number;
  durationMs: number;
  estimatedCost: number;
}

interface ToolCallData {
  runId: string;
  toolCallId: string | null;
  toolName: string;
  outputSize: number;
  durationMs: number;
}

export class Collector {
  private backendUrl: string;
  private apiKey: string;
  private requestBuffer: RequestSnapshot[] = [];
  private usageBuffer: UsageData[] = [];
  private toolCallBuffer: ToolCallData[] = [];
  private maxBufferSize: number = 100;

  constructor(backendUrl: string, apiKey: string) {
    this.backendUrl = backendUrl;
    this.apiKey = apiKey;
  }

  /**
   * 采集请求快照
   */
  async captureRequest(data: RequestSnapshot): Promise<void> {
    this.requestBuffer.push(data);

    // 每达到缓冲大小的一半时自动推送
    if (this.requestBuffer.length >= this.maxBufferSize / 2) {
      // 异步推送，不等待
      this.sendRequestsToBackend().catch((err) => {
        console.error('[TokenScope] Error sending requests:', err);
      });
    }
  }

  /**
   * 采集使用量数据
   */
  async captureUsage(data: UsageData): Promise<void> {
    this.usageBuffer.push(data);

    if (this.usageBuffer.length >= this.maxBufferSize / 2) {
      this.sendUsageToBackend().catch((err) => {
        console.error('[TokenScope] Error sending usage:', err);
      });
    }
  }

  /**
   * 采集工具调用数据
   */
  async captureToolCall(data: ToolCallData): Promise<void> {
    this.toolCallBuffer.push(data);

    if (this.toolCallBuffer.length >= this.maxBufferSize / 2) {
      this.sendToolCallsToBackend().catch((err) => {
        console.error('[TokenScope] Error sending tool calls:', err);
      });
    }
  }

  /**
   * 推送所有缓冲数据到后端
   */
  async flush(): Promise<void> {
    try {
      await Promise.all([
        this.sendRequestsToBackend(),
        this.sendUsageToBackend(),
        this.sendToolCallsToBackend(),
      ]);
    } catch (err) {
      console.error('[TokenScope] Error during flush:', err);
    }
  }

  /**
   * 推送请求快照到后端
   */
  private async sendRequestsToBackend(): Promise<void> {
    if (this.requestBuffer.length === 0) {
      return;
    }

    const batch = this.requestBuffer.splice(0, this.maxBufferSize);

    try {
      const response = await fetch(`${this.backendUrl}/api/v1/collections/requests`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${this.apiKey}`,
        },
        body: JSON.stringify({
          batch,
          timestamp: Date.now(),
        }),
      });

      if (!response.ok) {
        console.error(
          `[TokenScope] Failed to send requests: ${response.status} ${response.statusText}`
        );
        // 推送失败时重新放回缓冲，下次重试
        this.requestBuffer.unshift(...batch);
      }
    } catch (err) {
      console.error('[TokenScope] Network error sending requests:', err);
      // 网络错误时重新放回缓冲
      this.requestBuffer.unshift(...batch);
    }
  }

  /**
   * 推送使用量到后端
   */
  private async sendUsageToBackend(): Promise<void> {
    if (this.usageBuffer.length === 0) {
      return;
    }

    const batch = this.usageBuffer.splice(0, this.maxBufferSize);

    try {
      const response = await fetch(`${this.backendUrl}/api/v1/collections/usage`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${this.apiKey}`,
        },
        body: JSON.stringify({
          batch,
          timestamp: Date.now(),
        }),
      });

      if (!response.ok) {
        console.error(
          `[TokenScope] Failed to send usage: ${response.status} ${response.statusText}`
        );
        this.usageBuffer.unshift(...batch);
      }
    } catch (err) {
      console.error('[TokenScope] Network error sending usage:', err);
      this.usageBuffer.unshift(...batch);
    }
  }

  /**
   * 推送工具调用到后端
   */
  private async sendToolCallsToBackend(): Promise<void> {
    if (this.toolCallBuffer.length === 0) {
      return;
    }

    const batch = this.toolCallBuffer.splice(0, this.maxBufferSize);

    try {
      const response = await fetch(`${this.backendUrl}/api/v1/collections/tool-calls`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${this.apiKey}`,
        },
        body: JSON.stringify({
          batch,
          timestamp: Date.now(),
        }),
      });

      if (!response.ok) {
        console.error(
          `[TokenScope] Failed to send tool calls: ${response.status} ${response.statusText}`
        );
        this.toolCallBuffer.unshift(...batch);
      }
    } catch (err) {
      console.error('[TokenScope] Network error sending tool calls:', err);
      this.toolCallBuffer.unshift(...batch);
    }
  }

  /**
   * 获取当前缓冲状态（用于监控）
   */
  getBufferStats(): {
    requests: number;
    usage: number;
    toolCalls: number;
    total: number;
  } {
    return {
      requests: this.requestBuffer.length,
      usage: this.usageBuffer.length,
      toolCalls: this.toolCallBuffer.length,
      total: this.requestBuffer.length + this.usageBuffer.length + this.toolCallBuffer.length,
    };
  }
}
