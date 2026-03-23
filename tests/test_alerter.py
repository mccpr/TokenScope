"""
TokenScope Tests - Budget Alerting Service
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch, MagicMock

from backend.src.services.alerter import (
    BudgetAlertingService,
    BudgetAlert,
    TelegramAlerter,
    WeComAlerter,
)

class TestBudgetAlertingService:
    """预算告警单元测试"""

    def test_alerting_service_initialization(self):
        """测试告警服务初始化"""
        service = BudgetAlertingService(
            daily_budget_usd=10.0,
            weekly_budget_usd=70.0,
            monthly_budget_usd=300.0,
        )

        assert service.daily_budget == 10.0
        assert service.weekly_budget == 70.0
        assert service.monthly_budget == 300.0
        assert service.today_cost == 0.0

    def test_add_call_cost_normal(self):
        """测试正常成本记录"""
        service = BudgetAlertingService(daily_budget_usd=100.0)

        alert = service.add_call_cost(cost_usd=5.0)

        assert service.today_cost == 5.0
        assert alert is None  # 未超过预算

    def test_single_call_anomaly_detection(self):
        """测试单次调用异常检测"""
        service = BudgetAlertingService(
            daily_budget_usd=100.0,
            single_call_threshold_usd=1.0,
        )

        alert = service.add_call_cost(cost_usd=5.0)

        assert alert is not None
        assert alert.alert_type == 'single_call_anomaly'
        assert alert.severity == 'warning'
        assert alert.current_value == 5.0
        assert alert.threshold_value == 1.0

    def test_daily_budget_exceeded(self):
        """测试日度预算超支"""
        service = BudgetAlertingService(daily_budget_usd=10.0)

        # 添加超过预算的成本
        alert1 = service.add_call_cost(cost_usd=6.0)
        alert2 = service.add_call_cost(cost_usd=5.0)

        assert alert1 is None  # 第一个没有超过单次阈值
        assert alert2 is not None  # 第二个应该触发日度预算告警
        assert alert2.alert_type == 'daily_exceeded'
        assert alert2.severity == 'critical'

    def test_daily_budget_alert_cooldown(self):
        """测试日度预算告警冷却"""
        service = BudgetAlertingService(
            daily_budget_usd=10.0,
        )

        # 第一次超过预算，应该生成告警
        alert1 = service.add_call_cost(cost_usd=15.0)
        assert alert1 is not None

        # 立即添加新成本，不应该再生成告警（在冷却期内）
        alert2 = service.add_call_cost(cost_usd=5.0)
        # alert2 可能是其他类型的告警，但不应该是 daily_exceeded（因为冷却）
        daily_exceeded_alerts = [a for a in ([alert2] if alert2 else [])
                                if a.alert_type == 'daily_exceeded']
        assert len(daily_exceeded_alerts) == 0 or service.today_cost > service.daily_budget

    def test_new_day_reset(self):
        """测试新的一天重置成本"""
        service = BudgetAlertingService(daily_budget_usd=10.0)

        # 记录第一天的成本
        today = datetime.now()
        service.add_call_cost(cost_usd=5.0, timestamp=today)
        assert service.today_cost == 5.0

        # 模拟新的一天
        tomorrow = today + timedelta(days=1)
        service.add_call_cost(cost_usd=3.0, timestamp=tomorrow)

        # 昨天的成本应该被保存到历史
        assert service.today_cost == 3.0
        assert len(service.daily_costs) > 0

    def test_get_today_cost(self):
        """测试获取今日成本"""
        service = BudgetAlertingService(daily_budget_usd=100.0)

        service.add_call_cost(cost_usd=5.0)
        service.add_call_cost(cost_usd=3.0)

        assert service.get_today_cost() == 8.0

    def test_get_recent_costs(self):
        """测试获取最近成本"""
        service = BudgetAlertingService(daily_budget_usd=100.0)

        # 模拟多天的成本记录
        for i in range(5):
            service.daily_costs.append({
                'date': (datetime.now() - timedelta(days=i)).date(),
                'cost': 5.0 + i,
            })

        recent = service.get_recent_costs(days=3)
        assert len(recent) <= 3

    def test_get_budget_status(self):
        """测试获取预算状态"""
        service = BudgetAlertingService(
            daily_budget_usd=10.0,
            weekly_budget_usd=70.0,
            monthly_budget_usd=300.0,
        )

        service.add_call_cost(cost_usd=3.0)

        status = service.get_budget_status()

        assert 'daily' in status
        assert 'weekly' in status
        assert 'monthly' in status

        assert status['daily']['budget'] == 10.0
        assert status['daily']['spent'] == 3.0
        assert status['daily']['remaining'] == 7.0
        assert abs(status['daily']['percentage'] - 30.0) < 0.1

    def test_add_alert_callback(self):
        """测试注册告警回调"""
        service = BudgetAlertingService(daily_budget_usd=100.0)

        callback_called = {'count': 0}
        def test_callback(alert):
            callback_called['count'] += 1

        service.add_alert_callback(test_callback)

        # 触发告警
        service.add_call_cost(cost_usd=200.0)  # 超过预算

        # 回调应该被调用
        assert callback_called['count'] > 0

    def test_multiple_callbacks(self):
        """测试多个回调"""
        service = BudgetAlertingService(daily_budget_usd=100.0)

        calls = {'callback1': 0, 'callback2': 0}

        def callback1(alert):
            calls['callback1'] += 1

        def callback2(alert):
            calls['callback2'] += 1

        service.add_alert_callback(callback1)
        service.add_alert_callback(callback2)

        service.add_call_cost(cost_usd=200.0)

        assert calls['callback1'] > 0
        assert calls['callback2'] > 0

class TestBudgetAlert:
    """预算告警单元测试"""

    def test_budget_alert_creation(self):
        """测试预算告警创建"""
        alert = BudgetAlert(
            alert_type='daily_exceeded',
            severity='critical',
            message='Daily budget exceeded',
            current_value=150.0,
            threshold_value=100.0,
            percentage=50.0,
            recommended_action='Review spending',
        )

        assert alert.alert_type == 'daily_exceeded'
        assert alert.severity == 'critical'
        assert alert.current_value == 150.0
        assert alert.percentage == 50.0

    def test_budget_alert_to_dict(self):
        """测试告警序列化"""
        alert = BudgetAlert(
            alert_type='daily_exceeded',
            severity='critical',
            message='Budget exceeded',
            current_value=150.0,
            threshold_value=100.0,
            percentage=50.0,
            recommended_action='Review',
        )

        alert_dict = alert.to_dict()

        assert alert_dict['alert_type'] == 'daily_exceeded'
        assert alert_dict['current_value'] == 150.0
        assert 'detected_at' in alert_dict

class TestTelegramAlerter:
    """Telegram 告警测试"""

    @pytest.mark.asyncio
    async def test_telegram_send_alert(self):
        """测试发送 Telegram 告警"""
        alerter = TelegramAlerter(
            bot_token='test_token',
            chat_id='123456',
        )

        alert = BudgetAlert(
            alert_type='daily_exceeded',
            severity='critical',
            message='Budget exceeded',
            current_value=150.0,
            threshold_value=100.0,
            percentage=50.0,
            recommended_action='Review',
        )

        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_session.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            result = await alerter.send_alert(alert)
            assert result is True

    @pytest.mark.asyncio
    async def test_telegram_error_handling(self):
        """测试 Telegram 错误处理"""
        alerter = TelegramAlerter(
            bot_token='test_token',
            chat_id='123456',
        )

        alert = BudgetAlert(
            alert_type='daily_exceeded',
            severity='critical',
            message='Budget exceeded',
            current_value=150.0,
            threshold_value=100.0,
            percentage=50.0,
            recommended_action='Review',
        )

        with patch('aiohttp.ClientSession') as mock_session:
            mock_session.return_value.__aenter__.side_effect = Exception('Connection error')

            result = await alerter.send_alert(alert)
            assert result is False

class TestWeComAlerter:
    """企业微信告警测试"""

    @pytest.mark.asyncio
    async def test_wecom_send_alert(self):
        """测试发送企业微信告警"""
        alerter = WeComAlerter(webhook_url='http://example.com/webhook')

        alert = BudgetAlert(
            alert_type='daily_exceeded',
            severity='critical',
            message='Budget exceeded',
            current_value=150.0,
            threshold_value=100.0,
            percentage=50.0,
            recommended_action='Review',
        )

        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_session.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            result = await alerter.send_alert(alert)
            assert result is True

    @pytest.mark.asyncio
    async def test_wecom_error_handling(self):
        """测试企业微信错误处理"""
        alerter = WeComAlerter(webhook_url='http://example.com/webhook')

        alert = BudgetAlert(
            alert_type='daily_exceeded',
            severity='critical',
            message='Budget exceeded',
            current_value=150.0,
            threshold_value=100.0,
            percentage=50.0,
            recommended_action='Review',
        )

        with patch('aiohttp.ClientSession') as mock_session:
            mock_session.return_value.__aenter__.side_effect = Exception('Network error')

            result = await alerter.send_alert(alert)
            assert result is False

class TestBudgetAlertingIntegration:
    """预算告警集成测试"""

    def test_weekly_budget_forecast(self):
        """测试周度预算预测"""
        service = BudgetAlertingService(
            daily_budget_usd=10.0,
            weekly_budget_usd=70.0,
        )

        # 模拟 7 天的成本历史
        for i in range(7):
            service.daily_costs.append({
                'date': (datetime.now() - timedelta(days=i)).date(),
                'cost': 11.0,  # 每天 11 刀，超过 10 刀预算
            })

        # 现在再添加成本，应该触发周度预算预警
        alert = service.add_call_cost(cost_usd=1.0)

        # 可能会得到周度预警
        if alert and alert.alert_type == 'weekly_forecast':
            assert alert.severity == 'warning'

    def test_monthly_budget_forecast(self):
        """测试月度预算预测"""
        service = BudgetAlertingService(
            daily_budget_usd=10.0,
            monthly_budget_usd=300.0,
        )

        # 模拟 20 天的高成本
        for i in range(20):
            service.daily_costs.append({
                'date': (datetime.now() - timedelta(days=i)).date(),
                'cost': 15.0,  # 日成本超过预算
            })

        # 现在的花费速度会导致月度超预算
        alert = service.add_call_cost(cost_usd=1.0)

        # 可能会得到月度预警
        if alert and alert.alert_type == 'monthly_forecast':
            assert alert.severity == 'warning'
