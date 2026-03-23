"""
TokenScope Tests - Token Breakdown Service
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
import anthropic

from backend.src.services.breakdown import (
    TokenBreakdownService,
    TokenBreakdown,
    BreakdownResult,
    TokenWarning,
)

class TestTokenBreakdown:
    """Token 拆解单元测试"""

    @pytest.mark.asyncio
    async def test_breakdown_success(self, sample_system_prompt, sample_tools,
                                     sample_history, sample_user_message,
                                     breakdown_test_data, expected_breakdown):
        """测试成功的 Token 拆解"""

        with patch('backend.src.services.breakdown.anthropic.Anthropic') as mock_client_class:
            # 设置 mock
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            # 模拟 5 次 count_tokens 调用
            responses = [
                MagicMock(input_tokens=breakdown_test_data['r0']),
                MagicMock(input_tokens=breakdown_test_data['r1']),
                MagicMock(input_tokens=breakdown_test_data['r2']),
                MagicMock(input_tokens=breakdown_test_data['r3']),
                MagicMock(input_tokens=breakdown_test_data['r4']),
            ]
            mock_client.messages.count_tokens = MagicMock(side_effect=responses)

            # 创建服务并执行拆解
            service = TokenBreakdownService('test-api-key')
            result = await service.breakdown(
                system_prompt=sample_system_prompt,
                tools=sample_tools,
                history=sample_history,
                user_message=sample_user_message,
            )

            # 验证结果
            assert result.breakdown.total == expected_breakdown['total']
            assert result.breakdown.base_overhead == expected_breakdown['base_overhead']
            assert result.breakdown.system_prompt == expected_breakdown['system_prompt']
            assert result.breakdown.tools_schema == expected_breakdown['tools_schema']
            assert result.breakdown.history == expected_breakdown['history']
            assert result.breakdown.user_message == expected_breakdown['user_message']

            # 验证 API 调用次数
            assert mock_client.messages.count_tokens.call_count == 5

    @pytest.mark.asyncio
    async def test_breakdown_with_empty_inputs(self):
        """测试空输入的拆解"""

        with patch('backend.src.services.breakdown.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            # 模拟只有基础 Token 的情况
            responses = [
                MagicMock(input_tokens=45),   # r0
                MagicMock(input_tokens=45),   # r1
                MagicMock(input_tokens=45),   # r2
                MagicMock(input_tokens=45),   # r3
                MagicMock(input_tokens=45),   # r4
            ]
            mock_client.messages.count_tokens = MagicMock(side_effect=responses)

            service = TokenBreakdownService('test-api-key')
            result = await service.breakdown(
                system_prompt='',
                tools=[],
                history=[],
                user_message='',
            )

            # 所有部分都应该是 0
            assert result.breakdown.system_prompt == 0
            assert result.breakdown.tools_schema == 0
            assert result.breakdown.history == 0
            assert result.breakdown.user_message == 0

    @pytest.mark.asyncio
    async def test_breakdown_detects_tool_schema_waste(self, sample_system_prompt,
                                                        sample_tools, sample_history):
        """测试检测工具 Schema 浪费（W001）"""

        with patch('backend.src.services.breakdown.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            # 模拟：工具 Schema 占总 Token 的 65%
            total_tokens = 1000
            tools_tokens = 650

            responses = [
                MagicMock(input_tokens=50),   # r0
                MagicMock(input_tokens=100),  # r1 (+50)
                MagicMock(input_tokens=750),  # r2 (+650) <- 工具 Schema
                MagicMock(input_tokens=850),  # r3 (+100)
                MagicMock(input_tokens=1000), # r4 (+150)
            ]
            mock_client.messages.count_tokens = MagicMock(side_effect=responses)

            service = TokenBreakdownService('test-api-key')
            result = await service.breakdown(
                system_prompt=sample_system_prompt,
                tools=sample_tools,
                history=sample_history,
                user_message='test',
            )

            # 检查是否生成 W001 警告
            assert len(result.warnings) > 0
            w001_warnings = [w for w in result.warnings if w.type == 'W001']
            assert len(w001_warnings) > 0
            assert w001_warnings[0].impact_tokens > 0

    @pytest.mark.asyncio
    async def test_breakdown_detects_history_waste(self, sample_system_prompt):
        """测试检测历史对话浪费（W003）"""

        with patch('backend.src.services.breakdown.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            # 模拟：历史对话占总 Token 的 50%
            responses = [
                MagicMock(input_tokens=100),  # r0
                MagicMock(input_tokens=150),  # r1
                MagicMock(input_tokens=200),  # r2
                MagicMock(input_tokens=600),  # r3 (+400) <- 历史
                MagicMock(input_tokens=700),  # r4 (+100)
            ]
            mock_client.messages.count_tokens = MagicMock(side_effect=responses)

            service = TokenBreakdownService('test-api-key')
            history = [
                {"role": "user", "content": "Question 1"},
                {"role": "assistant", "content": "Answer 1" * 100},
                {"role": "user", "content": "Question 2"},
                {"role": "assistant", "content": "Answer 2" * 100},
            ]

            result = await service.breakdown(
                system_prompt=sample_system_prompt,
                tools=[],
                history=history,
                user_message='test',
            )

            # 检查是否生成 W003 警告
            w003_warnings = [w for w in result.warnings if w.type == 'W003']
            assert len(w003_warnings) > 0

    @pytest.mark.asyncio
    async def test_breakdown_retry_logic(self, sample_system_prompt):
        """测试重试逻辑"""

        with patch('backend.src.services.breakdown.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            # 第一次调用失败（RateLimitError），第二次成功
            success_response = MagicMock(input_tokens=100)
            mock_client.messages.count_tokens = MagicMock(
                side_effect=[
                    anthropic.RateLimitError('Rate limit', response=MagicMock(), body={}),
                    success_response,
                    success_response,
                    success_response,
                    success_response,
                    success_response,
                ]
            )

            service = TokenBreakdownService('test-api-key')

            # 应该成功重试
            result = await service.breakdown(
                system_prompt=sample_system_prompt,
                tools=[],
                history=[],
                user_message='test',
            )

            assert result.breakdown.total > 0
            # 验证重试后有额外的调用次数
            assert mock_client.messages.count_tokens.call_count > 5

    @pytest.mark.asyncio
    async def test_breakdown_max_retries_exceeded(self, sample_system_prompt):
        """测试超过最大重试次数"""

        with patch('backend.src.services.breakdown.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            # 一直失败
            mock_client.messages.count_tokens = MagicMock(
                side_effect=anthropic.RateLimitError('Rate limit', response=MagicMock(), body={})
            )

            service = TokenBreakdownService('test-api-key')

            # 应该抛出异常
            with pytest.raises(RuntimeError, match='Failed to count tokens after 3 retries'):
                await service.breakdown(
                    system_prompt=sample_system_prompt,
                    tools=[],
                    history=[],
                    user_message='test',
                )

    def test_token_breakdown_to_percentages(self, expected_breakdown):
        """测试百分比计算"""
        breakdown = TokenBreakdown(**expected_breakdown)
        percentages = breakdown.to_percentages()

        assert 'base_overhead' in percentages
        assert 'system_prompt' in percentages
        assert 'tools_schema' in percentages
        assert 'history' in percentages
        assert 'user_message' in percentages

        # 所有百分比加起来应该是 100%
        pct_values = [float(p.rstrip('%')) for p in percentages.values()]
        assert abs(sum(pct_values) - 100.0) < 0.1

    def test_breakdown_result_to_dict(self, expected_breakdown):
        """测试拆解结果序列化"""
        breakdown = TokenBreakdown(**expected_breakdown)
        warning = TokenWarning(
            type='W001',
            message='Test warning',
            impact_tokens=100,
            suggestion='Test suggestion',
        )
        result = BreakdownResult(breakdown=breakdown, warnings=[warning])

        result_dict = result.to_dict()

        assert 'total' in result_dict
        assert 'breakdown' in result_dict
        assert 'warnings' in result_dict
        assert result_dict['total'] == expected_breakdown['total']
        assert len(result_dict['warnings']) == 1
        assert result_dict['warnings'][0]['type'] == 'W001'

class TestTokenBreakdownEdgeCases:
    """Token 拆解边界情况测试"""

    @pytest.mark.asyncio
    async def test_breakdown_with_zero_total_tokens(self):
        """测试 Token 总数为 0 的情况"""

        with patch('backend.src.services.breakdown.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            # 所有调用都返回 0
            responses = [MagicMock(input_tokens=0) for _ in range(5)]
            mock_client.messages.count_tokens = MagicMock(side_effect=responses)

            service = TokenBreakdownService('test-api-key')
            result = await service.breakdown()

            assert result.breakdown.total == 0
            assert len(result.warnings) == 0

    @pytest.mark.asyncio
    async def test_breakdown_call_delay(self, sample_system_prompt):
        """测试 API 调用间隔是否正确"""

        with patch('backend.src.services.breakdown.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            responses = [MagicMock(input_tokens=100) for _ in range(5)]
            mock_client.messages.count_tokens = MagicMock(side_effect=responses)

            service = TokenBreakdownService('test-api-key', model='claude-3-5-sonnet-20241022')

            import time
            start_time = time.time()
            await service.breakdown(system_prompt=sample_system_prompt)
            elapsed = time.time() - start_time

            # 应该有至少 4 * 0.1 = 0.4 秒的延迟
            assert elapsed >= 0.4
