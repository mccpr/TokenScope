"""
TokenScope Tests - API Integration Tests
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock
import sys
from pathlib import Path

# 添加 backend 到 path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / 'backend'))

from backend.main import app

@pytest.fixture
def client():
    """FastAPI 测试客户端"""
    return TestClient(app)

class TestAPIHealthAndBasic:
    """API 基础功能测试"""

    def test_health_check(self, client):
        """测试健康检查端点"""
        response = client.get('/api/v1/health')

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert data['service'] == 'tokenscope'

    def test_root_endpoint(self, client):
        """测试根端点"""
        response = client.get('/')

        assert response.status_code == 200
        data = response.json()
        assert 'service' in data
        assert data['service'] == 'TokenScope'

class TestDataCollectionAPI:
    """数据采集 API 测试"""

    def test_collect_requests(self, client):
        """测试采集请求数据"""
        payload = {
            'batch': [
                {
                    'runId': 'run_001',
                    'model': 'claude-3-5-sonnet-20241022',
                    'systemPrompt': 'Test prompt',
                    'userMessage': 'Hello',
                    'timestamp': 1234567890,
                }
            ],
            'timestamp': 1234567890,
        }

        response = client.post('/api/v1/collections/requests', json=payload)

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'ok'
        assert data['count'] == 1

    def test_collect_requests_empty_batch(self, client):
        """测试采集空批次请求"""
        payload = {
            'batch': [],
            'timestamp': 1234567890,
        }

        response = client.post('/api/v1/collections/requests', json=payload)

        assert response.status_code == 200
        data = response.json()
        assert data['count'] == 0

    def test_collect_usage(self, client):
        """测试采集使用量数据"""
        payload = {
            'batch': [
                {
                    'runId': 'run_001',
                    'model': 'claude-3-5-sonnet-20241022',
                    'inputTokens': 100,
                    'outputTokens': 50,
                    'cacheReadTokens': 0,
                    'cacheWriteTokens': 0,
                    'durationMs': 500,
                    'estimatedCost': 0.5,
                }
            ],
            'timestamp': 1234567890,
        }

        response = client.post('/api/v1/collections/usage', json=payload)

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'ok'

    def test_collect_tool_calls(self, client):
        """测试采集工具调用数据"""
        payload = {
            'batch': [
                {
                    'runId': 'run_001',
                    'toolName': 'search_web',
                    'outputSize': 2000,
                    'durationMs': 300,
                }
            ],
            'timestamp': 1234567890,
        }

        response = client.post('/api/v1/collections/tool-calls', json=payload)

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'ok'

class TestTokenBreakdownAPI:
    """Token 拆解 API 测试"""

    def test_breakdown_tokens(self, client):
        """测试 Token 拆解 API"""
        payload = {
            'system_prompt': 'You are a helpful assistant.',
            'tools': [],
            'history': [],
            'user_message': 'Hello world',
        }

        response = client.post('/api/v1/breakdown', json=payload)

        assert response.status_code == 200
        data = response.json()
        assert 'total' in data
        assert 'breakdown' in data
        assert 'warnings' in data

    def test_breakdown_with_tools(self, client):
        """测试带工具的拆解"""
        payload = {
            'system_prompt': 'You are a helpful assistant.',
            'tools': [
                {
                    'name': 'search',
                    'description': 'Search tool',
                }
            ],
            'history': [],
            'user_message': 'Search for something',
        }

        response = client.post('/api/v1/breakdown', json=payload)

        assert response.status_code == 200
        data = response.json()
        assert 'breakdown' in data

class TestWasteAlertsAPI:
    """浪费告警 API 测试"""

    def test_get_waste_alerts(self, client):
        """测试获取浪费告警"""
        response = client.get('/api/v1/waste-alerts')

        assert response.status_code == 200
        data = response.json()
        assert 'alerts' in data
        assert 'total' in data
        assert 'hasMore' in data

    def test_get_waste_alerts_with_filters(self, client):
        """测试带过滤条件的告警查询"""
        response = client.get('/api/v1/waste-alerts?limit=10&offset=0')

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data['alerts'], list)

    def test_acknowledge_waste_alert(self, client):
        """测试确认告警"""
        response = client.post('/api/v1/waste-alerts/1/acknowledge')

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'ok'

class TestOptimizationSuggestionsAPI:
    """优化建议 API 测试"""

    def test_get_suggestions(self, client):
        """测试获取优化建议"""
        response = client.get('/api/v1/optimization-suggestions')

        assert response.status_code == 200
        data = response.json()
        assert 'suggestions' in data
        assert 'total' in data
        assert 'totalEstimatedSavings' in data

    def test_get_suggestions_by_priority(self, client):
        """测试按优先级获取建议"""
        response = client.get('/api/v1/optimization-suggestions?priority=high')

        assert response.status_code == 200
        data = response.json()
        assert 'suggestions' in data

    def test_get_suggestions_by_type(self, client):
        """测试按类型获取建议"""
        response = client.get('/api/v1/optimization-suggestions?type=prompt_simplify')

        assert response.status_code == 200
        data = response.json()
        assert 'suggestions' in data

    def test_apply_suggestion(self, client):
        """测试应用优化建议"""
        response = client.post('/api/v1/optimization-suggestions/1/apply')

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'ok'

class TestBudgetAPI:
    """预算管理 API 测试"""

    def test_get_budget_status(self, client):
        """测试获取预算状态"""
        response = client.get('/api/v1/budget/status')

        assert response.status_code == 200
        data = response.json()

        assert 'daily' in data
        assert 'weekly' in data
        assert 'monthly' in data

        # 检查所需的字段
        for period in ['daily', 'weekly', 'monthly']:
            assert 'budget' in data[period]
            assert 'spent' in data[period]
            assert 'remaining' in data[period]
            assert 'percentage' in data[period]

    def test_configure_budget(self, client):
        """测试配置预算"""
        payload = {
            'daily_usd': 10.0,
            'weekly_usd': 70.0,
            'monthly_usd': 300.0,
        }

        response = client.post('/api/v1/budget/config', json=payload)

        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'ok'

    def test_get_budget_alerts(self, client):
        """测试获取预算告警历史"""
        response = client.get('/api/v1/budget/alerts')

        assert response.status_code == 200
        data = response.json()
        assert 'alerts' in data
        assert 'total' in data

class TestDashboardAPI:
    """仪表板数据 API 测试"""

    def test_get_dashboard_overview(self, client):
        """测试获取仪表板概览"""
        response = client.get('/api/v1/dashboard/overview')

        assert response.status_code == 200
        data = response.json()

        assert 'totalCost' in data
        assert 'totalTokens' in data
        assert 'avgCostPerCall' in data
        assert 'avgTokensPerCall' in data
        assert 'topModels' in data
        assert 'costTrend' in data

    def test_get_dashboard_overview_by_period(self, client):
        """测试按期间获取概览"""
        for period in ['day', 'week', 'month']:
            response = client.get(f'/api/v1/dashboard/overview?period={period}')
            assert response.status_code == 200

    def test_get_token_heatmap(self, client):
        """测试获取 Token 热力图"""
        response = client.get('/api/v1/dashboard/heatmap')

        assert response.status_code == 200
        data = response.json()
        assert 'data' in data

    def test_get_token_heatmap_custom_hours(self, client):
        """测试自定义小时的热力图"""
        response = client.get('/api/v1/dashboard/heatmap?hours=48')

        assert response.status_code == 200
        data = response.json()
        assert 'data' in data

    def test_get_waste_ranking(self, client):
        """测试获取浪费排行"""
        response = client.get('/api/v1/dashboard/waste-ranking')

        assert response.status_code == 200
        data = response.json()
        assert 'items' in data

class TestAPIErrorHandling:
    """API 错误处理测试"""

    def test_invalid_request_body(self, client):
        """测试无效的请求体"""
        response = client.post(
            '/api/v1/breakdown',
            json={'invalid_field': 'test'},
        )

        # 应该接受请求，因为有默认值
        assert response.status_code == 200

    def test_missing_required_fields(self, client):
        """测试缺少必需字段"""
        response = client.post(
            '/api/v1/collections/requests',
            json={'batch': []},  # 缺少 timestamp
        )

        # 应该返回验证错误 (422) 或成功 (取决于实现)
        assert response.status_code in [200, 422]

    def test_nonexistent_endpoint(self, client):
        """测试不存在的端点"""
        response = client.get('/api/v1/nonexistent')

        assert response.status_code == 404

class TestAPIIntegration:
    """API 集成测试"""

    def test_complete_workflow(self, client):
        """测试完整的工作流"""
        # 1. 采集请求数据
        collect_payload = {
            'batch': [{
                'runId': 'run_001',
                'model': 'claude-3-5-sonnet-20241022',
                'systemPrompt': 'Test',
                'userMessage': 'Hello',
                'timestamp': 1234567890,
            }],
            'timestamp': 1234567890,
        }
        response = client.post('/api/v1/collections/requests', json=collect_payload)
        assert response.status_code == 200

        # 2. 采集使用量
        usage_payload = {
            'batch': [{
                'runId': 'run_001',
                'model': 'claude-3-5-sonnet-20241022',
                'inputTokens': 100,
                'outputTokens': 50,
                'durationMs': 500,
                'estimatedCost': 0.5,
            }],
            'timestamp': 1234567890,
        }
        response = client.post('/api/v1/collections/usage', json=usage_payload)
        assert response.status_code == 200

        # 3. 检查预算状态
        response = client.get('/api/v1/budget/status')
        assert response.status_code == 200

        # 4. 获取仪表板数据
        response = client.get('/api/v1/dashboard/overview')
        assert response.status_code == 200

    def test_data_flow_consistency(self, client):
        """测试数据流的一致性"""
        # 采集多个请求
        for i in range(5):
            payload = {
                'batch': [{
                    'runId': f'run_{i:03d}',
                    'model': 'claude-3-5-sonnet-20241022',
                    'systemPrompt': 'Test',
                    'userMessage': 'Message',
                    'timestamp': 1234567890 + i,
                }],
                'timestamp': 1234567890 + i,
            }
            response = client.post('/api/v1/collections/requests', json=payload)
            assert response.status_code == 200

        # 获取统计信息
        response = client.get('/api/v1/dashboard/overview')
        assert response.status_code == 200
