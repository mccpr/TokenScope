"""
TokenScope Budget Alerting Service
监控成本预算，超支时主动告警

告警类型：
- 日成本超阈值
- 单次调用超大（异常值检测）
- 周度 / 月度预算预警
"""

import logging
from dataclasses import dataclass, field
from typing import Optional, Callable, Any
from datetime import datetime, timedelta
from collections import deque

logger = logging.getLogger(__name__)

@dataclass
class BudgetAlert:
    """预算告警"""
    alert_type: str  # 'daily_exceeded', 'single_call_anomaly', 'weekly_forecast', 'monthly_forecast'
    severity: str  # 'critical', 'warning', 'info'
    message: str
    current_value: float  # 当前值（成本 / Token 数）
    threshold_value: float  # 阈值
    percentage: float  # 超过百分比
    recommended_action: str  # 建议行动
    detected_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        return {
            'alert_type': self.alert_type,
            'severity': self.severity,
            'message': self.message,
            'current_value': self.current_value,
            'threshold_value': self.threshold_value,
            'percentage': self.percentage,
            'recommended_action': self.recommended_action,
            'detected_at': self.detected_at.isoformat(),
        }

class BudgetAlertingService:
    """预算告警服务"""

    def __init__(
        self,
        daily_budget_usd: float,
        weekly_budget_usd: Optional[float] = None,
        monthly_budget_usd: Optional[float] = None,
        single_call_threshold_usd: float = 1.0,  # 单次调用超过 1 美元时警告
    ):
        """
        初始化预算告警服务

        Args:
            daily_budget_usd: 日度预算（美元）
            weekly_budget_usd: 周度预算（美元）
            monthly_budget_usd: 月度预算（美元）
            single_call_threshold_usd: 单次调用告警阈值（美元）
        """
        self.daily_budget = daily_budget_usd
        self.weekly_budget = weekly_budget_usd or daily_budget_usd * 7 * 1.1  # 周度预算略大于日均
        self.monthly_budget = monthly_budget_usd or daily_budget_usd * 30 * 1.1  # 月度预算
        self.single_call_threshold = single_call_threshold_usd

        # 历史成本记录
        self.daily_costs: deque = deque(maxlen=30)  # 最近 30 天
        self.hourly_costs: deque = deque(maxlen=24 * 30)  # 最近 30 天的小时成本

        # 今日成本追踪
        self.today_cost = 0.0
        self.today_date = datetime.now().date()

        # 告警回调
        self.alert_callbacks: list[Callable[[BudgetAlert], None]] = []

        # 告警去重
        self.last_daily_exceeded_alert: Optional[datetime] = None
        self.daily_exceeded_alert_cooldown_minutes = 60  # 同一类型告警 1 小时内只发一次

    def add_call_cost(self, cost_usd: float, timestamp: Optional[datetime] = None) -> Optional[BudgetAlert]:
        """
        记录一次 LLM 调用的成本

        Args:
            cost_usd: 调用成本（美元）
            timestamp: 调用时间戳（默认当前时间）

        Returns:
            BudgetAlert 或 None（如果触发了告警）
        """
        timestamp = timestamp or datetime.now()

        # 检查是否是新的一天
        current_date = timestamp.date()
        if current_date != self.today_date:
            # 如果是新的一天，保存昨天的成本到历史记录
            if self.today_cost > 0:
                self.daily_costs.append({
                    'date': self.today_date,
                    'cost': self.today_cost,
                })
            self.today_cost = 0.0
            self.today_date = current_date

        # 累加今日成本
        self.today_cost += cost_usd

        # 记录小时成本
        hour_key = timestamp.replace(minute=0, second=0, microsecond=0)
        self.hourly_costs.append({
            'hour': hour_key,
            'cost': cost_usd,
        })

        # 检查告警条件
        alerts = []

        # 1. 单次调用异常
        if cost_usd > self.single_call_threshold:
            alert = BudgetAlert(
                alert_type='single_call_anomaly',
                severity='warning',
                message=f'检测到单次调用成本异常高：${cost_usd:.4f}',
                current_value=cost_usd,
                threshold_value=self.single_call_threshold,
                percentage=(cost_usd - self.single_call_threshold) / self.single_call_threshold * 100,
                recommended_action='检查该调用使用的模型和 Token 数，考虑降级或优化',
            )
            alerts.append(alert)
            logger.warning(f'High cost single call detected: ${cost_usd:.4f}')

        # 2. 日度预算超支
        if self.today_cost > self.daily_budget:
            # 检查告警冷却
            now = datetime.now()
            if (self.last_daily_exceeded_alert is None or
                (now - self.last_daily_exceeded_alert).total_seconds() / 60 > self.daily_exceeded_alert_cooldown_minutes):

                alert = BudgetAlert(
                    alert_type='daily_exceeded',
                    severity='critical',
                    message=f'日度成本已超过预算：${self.today_cost:.2f} > ${self.daily_budget:.2f}',
                    current_value=self.today_cost,
                    threshold_value=self.daily_budget,
                    percentage=(self.today_cost - self.daily_budget) / self.daily_budget * 100,
                    recommended_action='立即审查今日的 LLM 调用，识别和消除异常流量',
                )
                alerts.append(alert)
                self.last_daily_exceeded_alert = now
                logger.error(f'Daily budget exceeded: ${self.today_cost:.2f} > ${self.daily_budget:.2f}')

        # 3. 周度预算预警（基于历史数据外推）
        weekly_cost = self._calculate_recent_cost(days=7)
        if weekly_cost > self.weekly_budget * 0.8:  # 80% 时发出预警
            alert = BudgetAlert(
                alert_type='weekly_forecast',
                severity='warning',
                message=f'周度成本预测将超过预算：预期 ${weekly_cost / 7 * 7:.2f} > ${self.weekly_budget:.2f}',
                current_value=weekly_cost,
                threshold_value=self.weekly_budget,
                percentage=(weekly_cost - self.weekly_budget) / self.weekly_budget * 100,
                recommended_action='持续监控成本趋势，准备实施成本优化措施',
            )
            alerts.append(alert)
            logger.warning(f'Weekly budget forecast alert: ${weekly_cost:.2f}')

        # 4. 月度预算预警
        monthly_cost = self._calculate_recent_cost(days=30)
        if monthly_cost > self.monthly_budget * 0.8:  # 80% 时发出预警
            alert = BudgetAlert(
                alert_type='monthly_forecast',
                severity='warning',
                message=f'月度成本预测将超过预算：预期 ${monthly_cost:.2f} > ${self.monthly_budget:.2f}',
                current_value=monthly_cost,
                threshold_value=self.monthly_budget,
                percentage=(monthly_cost - self.monthly_budget) / self.monthly_budget * 100,
                recommended_action='启动成本优化计划，考虑架构调整或模型降级',
            )
            alerts.append(alert)
            logger.warning(f'Monthly budget forecast alert: ${monthly_cost:.2f}')

        # 发送所有告警
        for alert in alerts:
            self._emit_alert(alert)

        return alerts[0] if alerts else None

    def add_alert_callback(self, callback: Callable[[BudgetAlert], None]) -> None:
        """
        注册告警回调函数

        Args:
            callback: 回调函数，签名 (alert: BudgetAlert) -> None
        """
        self.alert_callbacks.append(callback)

    def get_today_cost(self) -> float:
        """获取今日成本"""
        return self.today_cost

    def get_recent_costs(self, days: int = 7) -> dict[str, float]:
        """
        获取最近 N 天的成本

        Args:
            days: 天数

        Returns:
            日期到成本的映射
        """
        result = {}
        for entry in self.daily_costs:
            if len(result) < days:
                result[str(entry['date'])] = entry['cost']
        return result

    def get_budget_status(self) -> dict[str, Any]:
        """获取预算状态摘要"""
        today_remaining = max(0, self.daily_budget - self.today_cost)
        weekly_cost = self._calculate_recent_cost(days=7)
        monthly_cost = self._calculate_recent_cost(days=30)

        return {
            'daily': {
                'budget': self.daily_budget,
                'spent': self.today_cost,
                'remaining': today_remaining,
                'percentage': self.today_cost / self.daily_budget * 100 if self.daily_budget > 0 else 0,
            },
            'weekly': {
                'budget': self.weekly_budget,
                'spent': weekly_cost,
                'remaining': max(0, self.weekly_budget - weekly_cost),
                'percentage': weekly_cost / self.weekly_budget * 100 if self.weekly_budget > 0 else 0,
            },
            'monthly': {
                'budget': self.monthly_budget,
                'spent': monthly_cost,
                'remaining': max(0, self.monthly_budget - monthly_cost),
                'percentage': monthly_cost / self.monthly_budget * 100 if self.monthly_budget > 0 else 0,
            },
        }

    def _calculate_recent_cost(self, days: int) -> float:
        """计算最近 N 天的总成本"""
        total = 0.0
        count = 0

        for entry in self.daily_costs:
            if count >= days:
                break
            total += entry['cost']
            count += 1

        # 加上今天的成本
        total += self.today_cost

        return total

    def _emit_alert(self, alert: BudgetAlert) -> None:
        """发送告警"""
        logger.info(f'Emitting budget alert: {alert.alert_type}')

        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f'Error in alert callback: {e}', exc_info=True)

class TelegramAlerter:
    """Telegram 告警处理器"""

    def __init__(self, bot_token: str, chat_id: str):
        """
        初始化 Telegram 告警

        Args:
            bot_token: Telegram Bot Token
            chat_id: 目标 Chat ID
        """
        self.bot_token = bot_token
        self.chat_id = chat_id

    async def send_alert(self, alert: BudgetAlert) -> bool:
        """
        发送告警到 Telegram

        Args:
            alert: 告警内容

        Returns:
            bool: 是否成功发送
        """
        try:
            import aiohttp

            message = f'''🚨 TokenScope 预算告警

类型: {alert.alert_type}
严重级别: {alert.severity}

{alert.message}

当前值: ${alert.current_value:.2f}
阈值: ${alert.threshold_value:.2f}
超过: {alert.percentage:.1f}%

建议: {alert.recommended_action}
时间: {alert.detected_at.isoformat()}
'''

            async with aiohttp.ClientSession() as session:
                url = f'https://api.telegram.org/bot{self.bot_token}/sendMessage'
                async with session.post(
                    url,
                    json={'chat_id': self.chat_id, 'text': message},
                ) as resp:
                    return resp.status == 200

        except Exception as e:
            logger.error(f'Failed to send Telegram alert: {e}')
            return False

class WeComAlerter:
    """企业微信告警处理器"""

    def __init__(self, webhook_url: str):
        """
        初始化企业微信告警

        Args:
            webhook_url: 企业微信机器人 Webhook URL
        """
        self.webhook_url = webhook_url

    async def send_alert(self, alert: BudgetAlert) -> bool:
        """
        发送告警到企业微信

        Args:
            alert: 告警内容

        Returns:
            bool: 是否成功发送
        """
        try:
            import aiohttp

            severity_emoji = {
                'critical': '🔴',
                'warning': '🟡',
                'info': '🔵',
            }

            payload = {
                'msgtype': 'text',
                'text': {
                    'content': f'''{severity_emoji.get(alert.severity, '❓')} TokenScope 预算告警

类型: {alert.alert_type}
严重级别: {alert.severity}

{alert.message}

当前值: ¥{alert.current_value:.2f}
阈值: ¥{alert.threshold_value:.2f}
超过: {alert.percentage:.1f}%

建议: {alert.recommended_action}
时间: {alert.detected_at.isoformat()}'''
                }
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(self.webhook_url, json=payload) as resp:
                    return resp.status == 200

        except Exception as e:
            logger.error(f'Failed to send WeChat alert: {e}')
            return False
