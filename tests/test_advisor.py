"""
TokenScope Tests - Optimization Advisor Service
"""

import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
import anthropic

from backend.src.services.advisor import (
    OptimizationAdvisor,
    OptimizationSuggestion,
)

class TestOptimizationAdvisor:
    """优化建议生成单元测试"""

    @pytest.mark.asyncio
    async def test_advisor_initialization(self):
        """测试 Advisor 初始化"""
        advisor = OptimizationAdvisor('test-api-key')

        assert advisor.model == 'claude-3-haiku-20240307'
        assert 'claude-3-haiku-20240307' in advisor.model_costs

    @pytest.mark.asyncio
    async def test_suggest_prompt_simplification_success(self):
        """测试成功生成 Prompt 精简建议"""

        long_prompt = """You are a helpful assistant designed to help users with various tasks.
Your main responsibilities include:
1. Answering questions accurately and comprehensively
2. Providing helpful suggestions and recommendations
3. Clarifying ambiguous queries
4. Maintaining a professional and respectful tone
5. Never providing harmful or illegal information

Always ensure your responses are:
- Accurate and factually correct
- Clear and easy to understand
- Appropriately detailed for the user's needs
- Helpful and constructive

Examples of good responses include:
- Direct answers to straightforward questions
- Comprehensive explanations with examples
- Step-by-step guidance for complex tasks"""

        simplified_prompt = """You are a helpful assistant. Answer questions accurately, provide suggestions, and maintain a professional tone. Never provide harmful or illegal information."""

        mock_response = {
            'simplified_prompt': simplified_prompt,
            'estimated_tokens': 25,
            'explanation': 'Removed unnecessary repetition and consolidated guidelines'
        }

        with patch('backend.src.services.advisor.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            # 模拟 Haiku 响应
            mock_message = MagicMock()
            mock_message.content = [MagicMock(text=json.dumps(mock_response))]
            mock_client.messages.create = MagicMock(return_value=mock_message)

            advisor = OptimizationAdvisor('test-api-key')
            suggestion = await advisor.suggest_prompt_simplification(
                current_prompt=long_prompt,
                current_tokens=90,
                daily_calls=100,
                daily_token_cost=3.0,
            )

            assert suggestion is not None
            assert suggestion.suggestion_type == 'prompt_simplify'
            assert suggestion.current_tokens == 90
            assert suggestion.estimated_tokens_after == 25
            assert suggestion.estimated_savings_tokens == 65
            assert suggestion.priority == 'high'

    @pytest.mark.asyncio
    async def test_suggest_prompt_no_savings(self):
        """测试无法节省 Token 时不生成建议"""

        prompt = "Short prompt"
        mock_response = {
            'simplified_prompt': "Short prompt",
            'estimated_tokens': 10,
            'explanation': 'Already optimal'
        }

        with patch('backend.src.services.advisor.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            mock_message = MagicMock()
            mock_message.content = [MagicMock(text=json.dumps(mock_response))]
            mock_client.messages.create = MagicMock(return_value=mock_message)

            advisor = OptimizationAdvisor('test-api-key')
            suggestion = await advisor.suggest_prompt_simplification(
                current_prompt=prompt,
                current_tokens=10,
                daily_calls=100,
            )

            # 没有节省，不应该生成建议
            assert suggestion is None

    @pytest.mark.asyncio
    async def test_suggest_tool_schema_simplification(self):
        """测试工具 Schema 精简建议"""

        tools = [
            {
                "name": "search",
                "description": "Search the web for information about any topic with detailed descriptions and explanations"
            },
            {
                "name": "weather",
                "description": "Get weather information for a specified location with comprehensive meteorological data"
            }
        ]

        mock_response = {
            'main_issues': ['Verbose descriptions', 'Redundant explanations'],
            'estimated_reduction_pct': 40,
            'recommendations': [
                'Shorten descriptions to one sentence',
                'Remove examples from tool definitions',
                'Consolidate similar tools'
            ]
        }

        with patch('backend.src.services.advisor.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            mock_message = MagicMock()
            mock_message.content = [MagicMock(text=json.dumps(mock_response))]
            mock_client.messages.create = MagicMock(return_value=mock_message)

            advisor = OptimizationAdvisor('test-api-key')
            suggestion = await advisor.suggest_tool_schema_simplification(
                tools=tools,
                current_tokens=2800,
                daily_calls=100,
            )

            assert suggestion is not None
            assert suggestion.suggestion_type == 'tool_schema_simplify'
            assert suggestion.estimated_savings_tokens == 1120  # 40% of 2800
            assert suggestion.priority == 'high'
            assert suggestion.difficulty == 'medium'

    @pytest.mark.asyncio
    async def test_suggest_cache_annotation(self):
        """测试缓存标注建议"""

        advisor = OptimizationAdvisor('test-api-key')
        suggestion = await advisor.suggest_cache_annotation(
            system_prompt="Long system prompt content",
            usage_frequency=5,
            current_tokens=500,
            daily_calls=100,
        )

        assert suggestion is not None
        assert suggestion.suggestion_type == 'cache_annotation'
        assert suggestion.priority == 'high'
        assert 'cache_control' in suggestion.code_example
        assert suggestion.estimated_savings_tokens > 0

    @pytest.mark.asyncio
    async def test_suggest_cache_low_frequency(self):
        """测试低频率时不建议缓存"""

        advisor = OptimizationAdvisor('test-api-key')
        suggestion = await advisor.suggest_cache_annotation(
            system_prompt="System prompt",
            usage_frequency=1,  # 太低
            current_tokens=500,
        )

        # 不值得加缓存
        assert suggestion is None

    @pytest.mark.asyncio
    async def test_advisor_api_error_handling(self):
        """测试 API 错误处理"""

        with patch('backend.src.services.advisor.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            mock_client.messages.create = MagicMock(
                side_effect=anthropic.APIError('API error', response=MagicMock(), body={})
            )

            advisor = OptimizationAdvisor('test-api-key')
            suggestion = await advisor.suggest_prompt_simplification(
                current_prompt="test",
                current_tokens=50,
            )

            # 错误时应该返回 None
            assert suggestion is None

    def test_suggestion_to_dict(self):
        """测试建议序列化"""
        suggestion = OptimizationSuggestion(
            suggestion_id='test_1',
            suggestion_type='prompt_simplify',
            title='Test Suggestion',
            problem='Test problem',
            current_tokens=100,
            estimated_tokens_after=50,
            estimated_savings_tokens=50,
            estimated_monthly_savings=10.5,
            difficulty='easy',
            priority='high',
            recommendation='Test recommendation',
        )

        suggestion_dict = suggestion.to_dict()

        assert suggestion_dict['suggestion_id'] == 'test_1'
        assert suggestion_dict['title'] == 'Test Suggestion'
        assert suggestion_dict['current_tokens'] == 100
        assert suggestion_dict['estimated_monthly_savings'] == 10.5

    def test_generate_diff(self):
        """测试 Diff 生成"""
        advisor = OptimizationAdvisor('test-api-key')

        original = "Line 1\nLine 2\nLine 3"
        modified = "Line 1 modified\nLine 2\nLine 3"

        diff = advisor._generate_diff(original, modified)

        assert '---' in diff
        assert '+++' in diff
        assert '- Line 1' in diff
        assert '+ Line 1 modified' in diff

class TestOptimizationAdvisorIntegration:
    """优化建议生成集成测试"""

    @pytest.mark.asyncio
    async def test_multiple_suggestions_generation(self):
        """测试生成多个建议"""

        long_prompt = "Very long system prompt " * 50
        tools = [{"name": "tool_1", "description": "Tool description " * 100}]

        with patch('backend.src.services.advisor.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            # 模拟两个成功的响应
            responses = []

            # Prompt 简化响应
            prompt_response = {
                'simplified_prompt': 'Short prompt',
                'estimated_tokens': 5,
                'explanation': 'Simplified'
            }

            # 工具 Schema 简化响应
            tool_response = {
                'main_issues': ['Too verbose'],
                'estimated_reduction_pct': 50,
                'recommendations': ['Shorten']
            }

            prompt_msg = MagicMock()
            prompt_msg.content = [MagicMock(text=json.dumps(prompt_response))]

            tool_msg = MagicMock()
            tool_msg.content = [MagicMock(text=json.dumps(tool_response))]

            mock_client.messages.create = MagicMock(side_effect=[prompt_msg, tool_msg])

            advisor = OptimizationAdvisor('test-api-key')

            # 生成两个建议
            suggestion1 = await advisor.suggest_prompt_simplification(
                current_prompt=long_prompt,
                current_tokens=100,
            )

            suggestion2 = await advisor.suggest_tool_schema_simplification(
                tools=tools,
                current_tokens=5000,
            )

            assert suggestion1 is not None
            assert suggestion2 is not None
            assert suggestion1.suggestion_type != suggestion2.suggestion_type

    @pytest.mark.asyncio
    async def test_invalid_api_response(self):
        """测试处理无效的 API 响应"""

        with patch('backend.src.services.advisor.anthropic.Anthropic') as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value = mock_client

            # 返回无效的 JSON
            mock_message = MagicMock()
            mock_message.content = [MagicMock(text='Invalid JSON response')]
            mock_client.messages.create = MagicMock(return_value=mock_message)

            advisor = OptimizationAdvisor('test-api-key')
            suggestion = await advisor.suggest_prompt_simplification(
                current_prompt="test",
                current_tokens=50,
            )

            # 无效响应应该返回 None
            assert suggestion is None
