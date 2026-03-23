"""
TokenScope Tests - Shared Fixtures and Configuration
"""

import pytest
import asyncio
from unittest.mock import Mock, MagicMock, AsyncMock, patch
from datetime import datetime, timedelta
import sys
from pathlib import Path

# 添加 backend 到 path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / 'backend'))

@pytest.fixture
def event_loop():
    """为异步测试提供 event loop"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def mock_anthropic_client():
    """Mock Anthropic API 客户端"""
    client = AsyncMock()
    client.messages.count_tokens = AsyncMock()
    client.messages.create = AsyncMock()
    return client

@pytest.fixture
def sample_system_prompt():
    """示例 System Prompt"""
    return """You are a helpful assistant.
You help users with various tasks.
Always be polite and concise.
Provide accurate information."""

@pytest.fixture
def sample_tools():
    """示例工具列表"""
    return [
        {
            "name": "search_web",
            "description": "Search the web for information",
            "input_schema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "num_results": {"type": "integer", "default": 10}
                },
                "required": ["query"]
            }
        },
        {
            "name": "get_weather",
            "description": "Get weather information for a location",
            "input_schema": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "City name or coordinates"},
                    "unit": {"type": "string", "enum": ["celsius", "fahrenheit"], "default": "celsius"}
                },
                "required": ["location"]
            }
        }
    ]

@pytest.fixture
def sample_history():
    """示例对话历史"""
    return [
        {"role": "user", "content": "What is the weather today?"},
        {"role": "assistant", "content": "I'll check the weather for you. Could you tell me your location?"},
        {"role": "user", "content": "I'm in Beijing, China"},
    ]

@pytest.fixture
def sample_user_message():
    """示例用户消息"""
    return "Tell me more about Beijing's weather and provide me with a 5-day forecast."

@pytest.fixture
def mock_db_session():
    """Mock 数据库 session"""
    session = MagicMock()
    session.add = MagicMock()
    session.commit = MagicMock()
    session.query = MagicMock()
    session.close = MagicMock()
    return session

# 测试配置
@pytest.fixture
def test_config():
    """测试配置"""
    return {
        'anthropic_api_key': 'test-key-123',
        'model': 'claude-3-5-sonnet-20241022',
        'daily_budget_usd': 10.0,
        'single_call_threshold_usd': 1.0,
        'telegram_bot_token': 'test-bot-token',
        'telegram_chat_id': '123456',
    }

@pytest.fixture
def mock_count_tokens_response():
    """Mock count_tokens API 响应"""
    response = Mock()
    response.input_tokens = 100
    return response

@pytest.fixture
def breakdown_test_data():
    """拆解测试数据"""
    return {
        'r0': 45,   # 基础开销
        'r1': 425,  # +system_prompt
        'r2': 3225, # +tools
        'r3': 4145, # +history
        'r4': 4250, # +user_message
    }

@pytest.fixture
def expected_breakdown():
    """预期的拆解结果"""
    return {
        'total': 4250,
        'base_overhead': 45,
        'system_prompt': 380,
        'tools_schema': 2800,
        'history': 920,
        'user_message': 105,
    }

# 便利函数
def async_test(coro):
    """用于运行异步测试的装饰器"""
    def wrapper(*args, **kwargs):
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(coro(*args, **kwargs))
    return wrapper
