"""
TokenScope Token Breakdown Service
使用差值法精确拆解 Token 消耗到各个部分

核心原理：
  r0 = count(最小占位符)
  r1 = count(+system_prompt)
  r2 = count(+tools)
  r3 = count(+history)
  r4 = count(+user_message)

  system_prompt = r1 - r0
  tools_schema = r2 - r1
  history = r3 - r2
  user_message = r4 - r3
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field, asdict
from typing import Any, Optional
import anthropic

logger = logging.getLogger(__name__)

# 浪费警告模板
@dataclass
class TokenWarning:
    """Token 浪费警告"""
    type: str  # 警告类型ID：W001, W002, W003, W004, W005
    message: str  # 人类可读的警告信息
    impact_tokens: int  # 浪费的 Token 数
    suggestion: str  # 优化建议

@dataclass
class TokenBreakdown:
    """Token 拆解结果"""
    total: int  # 总 Token 数
    base_overhead: int = 0  # 基础开销
    system_prompt: int = 0  # System Prompt
    tools_schema: int = 0  # 工具描述 Schema
    history: int = 0  # 对话历史
    user_message: int = 0  # 用户消息

    # 百分比计算
    def to_percentages(self) -> dict[str, str]:
        """计算各部分百分比"""
        if self.total == 0:
            return {
                'base_overhead': '0%',
                'system_prompt': '0%',
                'tools_schema': '0%',
                'history': '0%',
                'user_message': '0%',
            }
        return {
            'base_overhead': f"{self.base_overhead * 100 / self.total:.1f}%",
            'system_prompt': f"{self.system_prompt * 100 / self.total:.1f}%",
            'tools_schema': f"{self.tools_schema * 100 / self.total:.1f}%",
            'history': f"{self.history * 100 / self.total:.1f}%",
            'user_message': f"{self.user_message * 100 / self.total:.1f}%",
        }

@dataclass
class BreakdownResult:
    """完整的拆解结果"""
    breakdown: TokenBreakdown
    warnings: list[TokenWarning] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """转换为字典"""
        percentages = self.breakdown.to_percentages()
        return {
            'total': self.breakdown.total,
            'breakdown': {
                'base_overhead': {
                    'tokens': self.breakdown.base_overhead,
                    'pct': percentages['base_overhead'],
                },
                'system_prompt': {
                    'tokens': self.breakdown.system_prompt,
                    'pct': percentages['system_prompt'],
                },
                'tools_schema': {
                    'tokens': self.breakdown.tools_schema,
                    'pct': percentages['tools_schema'],
                },
                'history': {
                    'tokens': self.breakdown.history,
                    'pct': percentages['history'],
                },
                'user_message': {
                    'tokens': self.breakdown.user_message,
                    'pct': percentages['user_message'],
                },
            },
            'warnings': [
                {
                    'type': w.type,
                    'message': w.message,
                    'impact_tokens': w.impact_tokens,
                    'suggestion': w.suggestion,
                }
                for w in self.warnings
            ],
        }

class TokenBreakdownService:
    """Token 拆解服务"""

    # 最小占位符消息，用于计算基础开销
    MIN_PLACEHOLDER = [{'type': 'text', 'text': 'x'}]

    def __init__(self, api_key: str, model: str = 'claude-3-5-sonnet-20241022'):
        """
        初始化服务

        Args:
            api_key: Anthropic API Key
            model: 使用的模型
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.call_delay = 0.1  # 调用延迟（秒），避免速率限制

    async def breakdown(
        self,
        system_prompt: str = '',
        tools: Optional[list[dict]] = None,
        history: Optional[list[dict]] = None,
        user_message: str = '',
    ) -> BreakdownResult:
        """
        执行 Token 拆解

        Args:
            system_prompt: System Prompt
            tools: 工具列表
            history: 对话历史
            user_message: 用户消息

        Returns:
            BreakdownResult: 拆解结果及警告
        """
        tools = tools or []
        history = history or []

        logger.info('Starting token breakdown...')

        try:
            # 执行 5 次差值法调用，每次间隔 100ms
            results = await self._run_diff_calls(
                system_prompt=system_prompt,
                tools=tools,
                history=history,
                user_message=user_message,
            )

            breakdown = results

            # 验证拆解结果
            calculated_total = (
                breakdown.base_overhead
                + breakdown.system_prompt
                + breakdown.tools_schema
                + breakdown.history
                + breakdown.user_message
            )

            if calculated_total != breakdown.total:
                logger.warning(
                    f'Breakdown sum mismatch: calculated={calculated_total}, total={breakdown.total}'
                )

            # 检测浪费模式
            warnings = self._detect_waste_patterns(breakdown)

            result = BreakdownResult(breakdown=breakdown, warnings=warnings)
            logger.info(f'Breakdown complete: {breakdown.to_percentages()}')

            return result

        except Exception as e:
            logger.error(f'Token breakdown failed: {e}', exc_info=True)
            raise

    async def _run_diff_calls(
        self,
        system_prompt: str,
        tools: list[dict],
        history: list[dict],
        user_message: str,
    ) -> TokenBreakdown:
        """
        执行 5 次差值法 API 调用

        每次调用间隔 100ms，获取：
        r0: 基础开销
        r1: +system_prompt
        r2: +tools
        r3: +history
        r4: +user_message
        """
        r0 = await self._count_tokens_with_retry(
            system_prompt='',
            tools=[],
            messages=[{'type': 'text', 'text': 'x'}],
        )
        logger.info(f'r0 (base): {r0}')
        await asyncio.sleep(self.call_delay)

        r1 = await self._count_tokens_with_retry(
            system_prompt=system_prompt,
            tools=[],
            messages=[{'type': 'text', 'text': 'x'}],
        )
        logger.info(f'r1 (base + system_prompt): {r1}')
        await asyncio.sleep(self.call_delay)

        r2 = await self._count_tokens_with_retry(
            system_prompt=system_prompt,
            tools=tools,
            messages=[{'type': 'text', 'text': 'x'}],
        )
        logger.info(f'r2 (+ tools): {r2}')
        await asyncio.sleep(self.call_delay)

        r3 = await self._count_tokens_with_retry(
            system_prompt=system_prompt,
            tools=tools,
            messages=history + [{'type': 'text', 'text': 'x'}],
        )
        logger.info(f'r3 (+ history): {r3}')
        await asyncio.sleep(self.call_delay)

        r4 = await self._count_tokens_with_retry(
            system_prompt=system_prompt,
            tools=tools,
            messages=history + [{'type': 'text', 'text': user_message or 'x'}],
        )
        logger.info(f'r4 (+ user_message): {r4}')

        # 计算各部分
        base_overhead = r0
        system_prompt_tokens = max(0, r1 - r0)
        tools_schema_tokens = max(0, r2 - r1)
        history_tokens = max(0, r3 - r2)
        user_message_tokens = max(0, r4 - r3)
        total = r4

        return TokenBreakdown(
            total=total,
            base_overhead=base_overhead,
            system_prompt=system_prompt_tokens,
            tools_schema=tools_schema_tokens,
            history=history_tokens,
            user_message=user_message_tokens,
        )

    async def _count_tokens_with_retry(
        self,
        system_prompt: str = '',
        tools: Optional[list[dict]] = None,
        messages: Optional[list[dict]] = None,
        max_retries: int = 3,
    ) -> int:
        """
        调用 count_tokens API，包含重试逻辑

        Args:
            system_prompt: System Prompt
            tools: 工具列表
            messages: 消息内容
            max_retries: 最大重试次数

        Returns:
            int: Token 计数
        """
        tools = tools or []
        messages = messages or []

        for attempt in range(max_retries):
            try:
                response = self.client.messages.count_tokens(
                    model=self.model,
                    system=system_prompt if system_prompt else None,
                    tools=tools if tools else None,
                    messages=messages,
                )
                return response.input_tokens

            except anthropic.RateLimitError as e:
                wait_time = (2 ** attempt)  # 指数退避
                logger.warning(
                    f'Rate limit hit, retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})'
                )
                await asyncio.sleep(wait_time)

            except anthropic.APIError as e:
                if attempt == max_retries - 1:
                    logger.error(f'API error after {max_retries} retries: {e}')
                    raise
                wait_time = 1 + attempt
                logger.warning(f'API error, retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})')
                await asyncio.sleep(wait_time)

        raise RuntimeError(f'Failed to count tokens after {max_retries} retries')

    def _detect_waste_patterns(self, breakdown: TokenBreakdown) -> list[TokenWarning]:
        """
        检测浪费模式

        W001: 工具 Schema 过载（> 50%）
        W002: 重复上下文未缓存（由后端检测）
        W003: 历史对话膨胀（> 40%）
        W004: 模型大材小用（由后端检测）
        W005: 工具结果冗余（由后端检测）

        Returns:
            list[TokenWarning]: 检测到的浪费警告
        """
        warnings = []

        if breakdown.total == 0:
            return warnings

        # W001: 工具 Schema 过载
        tools_pct = breakdown.tools_schema * 100 / breakdown.total
        if tools_pct > 50.0:
            warnings.append(TokenWarning(
                type='W001',
                message=f'工具描述占总 Token 的 {tools_pct:.1f}%，超过阈值 50%',
                impact_tokens=int(breakdown.tools_schema * 0.5),  # 保守估计可节省 50%
                suggestion='精简工具描述，使用简短的描述而不是详细的参数说明',
            ))

        # W003: 历史对话膨胀
        history_pct = breakdown.history * 100 / breakdown.total
        if history_pct > 40.0:
            warnings.append(TokenWarning(
                type='W003',
                message=f'历史对话占总 Token 的 {history_pct:.1f}%，超过阈值 40%',
                impact_tokens=int(breakdown.history * 0.3),  # 保守估计可节省 30%
                suggestion='实现对话历史压缩或上下文窗口滑动机制',
            ))

        # W002, W004, W005 由后端检测（需要更多的上下文信息）

        return warnings
