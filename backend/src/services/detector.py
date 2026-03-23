"""
TokenScope Waste Detection Service
检测 5 种浪费模式并生成告警

浪费模式定义：
- W001: 工具 Schema 过载（> 50%）[在 breakdown.py 中检测]
- W002: 重复上下文未缓存（相同 system_prompt 3+ 次无 cache_control）
- W003: 历史对话膨胀（> 40%）[在 breakdown.py 中检测]
- W004: 模型大材小用（工具选择/参数提取用 Sonnet）
- W005: 工具结果冗余（工具返回 > 5000 字符）
"""

import logging
from dataclasses import dataclass
from typing import Optional, Any
from collections import defaultdict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# 浪费检测阈值配置
WASTE_THRESHOLDS = {
    'W001_tools_pct': 50.0,        # 工具 Schema 占比 > 50%
    'W002_cache_miss': 3,           # 相同 System Prompt 出现 3+ 次无缓存
    'W003_history_pct': 40.0,      # 历史对话占比 > 40%
    'W004_model_waste': 'sonnet',   # 不应该用 Sonnet 的任务类型
    'W005_tool_output': 5000,       # 工具输出 > 5000 字符
}

@dataclass
class WasteAlert:
    """浪费检测告警"""
    warning_type: str  # W001, W002, W003, W004, W005
    severity: str  # 'critical', 'high', 'medium', 'low'
    message: str  # 人类可读信息
    affected_calls: int  # 受影响的调用数
    estimated_wasted_tokens: int  # 估计浪费的 Token 数
    estimated_savings_tokens: int  # 估计可节省的 Token 数
    recommendation: str  # 优化建议
    detected_at: datetime = None

    def __post_init__(self):
        if self.detected_at is None:
            self.detected_at = datetime.now()

    def to_dict(self) -> dict[str, Any]:
        return {
            'warning_type': self.warning_type,
            'severity': self.severity,
            'message': self.message,
            'affected_calls': self.affected_calls,
            'estimated_wasted_tokens': self.estimated_wasted_tokens,
            'estimated_savings_tokens': self.estimated_savings_tokens,
            'recommendation': self.recommendation,
            'detected_at': self.detected_at.isoformat(),
        }

class WasteDetector:
    """浪费模式检测器"""

    def __init__(self):
        """初始化检测器"""
        # 用于 W002 检测：记录最近 24 小时内的 system_prompt 出现次数和缓存状态
        self.system_prompt_history: dict[str, list[dict]] = defaultdict(list)

        # 用于 W004 检测：记录模型使用历史
        self.model_usage_history: list[dict] = []

        # 缓冲的告警，避免重复
        self.alert_buffer: dict[str, WasteAlert] = {}

    def detect_w002_cache_miss(
        self,
        system_prompt: str,
        cache_control: Optional[dict] = None,
        run_id: str = '',
    ) -> Optional[WasteAlert]:
        """
        检测 W002：重复上下文未缓存

        规则：同一个 system_prompt 在 24 小时内出现 3+ 次，
        但没有使用 cache_control 标注，则触发告警

        Args:
            system_prompt: System Prompt 内容
            cache_control: Anthropic cache_control 配置
            run_id: 运行 ID（用于去重）

        Returns:
            WasteAlert 或 None
        """
        # 清理 24 小时外的历史记录
        now = datetime.now()
        cutoff_time = now - timedelta(hours=24)
        self.system_prompt_history[system_prompt] = [
            entry for entry in self.system_prompt_history[system_prompt]
            if entry['timestamp'] > cutoff_time
        ]

        # 记录本次调用
        self.system_prompt_history[system_prompt].append({
            'timestamp': now,
            'has_cache_control': cache_control is not None,
            'run_id': run_id,
        })

        # 检测条件
        entries = self.system_prompt_history[system_prompt]
        if len(entries) < 3:
            return None

        # 检查是否有缓存控制
        has_cache_control = any(e['has_cache_control'] for e in entries)
        if has_cache_control:
            return None

        # 生成告警
        # 计算可节省的 Token（假设 system_prompt 平均 500 tokens，缓存命中时节省 90%）
        avg_system_prompt_tokens = 500
        cached_times = len(entries) - 1
        estimated_savings = avg_system_prompt_tokens * cached_times * 0.9

        logger.warning(f'W002 detected: {len(entries)} calls with same system_prompt without cache')

        return WasteAlert(
            warning_type='W002',
            severity='high',
            message=f'相同 System Prompt 在 24 小时内出现 {len(entries)} 次，但未使用缓存',
            affected_calls=len(entries),
            estimated_wasted_tokens=int(avg_system_prompt_tokens * cached_times),
            estimated_savings_tokens=int(estimated_savings),
            recommendation='在 system_prompt 上添加 Anthropic cache_control 标注以启用提示缓存',
        )

    def detect_w004_model_waste(
        self,
        model: str,
        task_type: Optional[str] = None,
        is_tool_use: bool = False,
        run_id: str = '',
    ) -> Optional[WasteAlert]:
        """
        检测 W004：模型大材小用

        规则：
        - 使用高成本模型（Sonnet、Opus）做简单任务（工具选择、参数提取）
        - 应该降级到 Haiku 或更便宜的模型

        Args:
            model: 使用的模型名称
            task_type: 任务类型（'tool_selection', 'parameter_extraction' 等）
            is_tool_use: 是否是工具使用任务
            run_id: 运行 ID

        Returns:
            WasteAlert 或 None
        """
        # 费用高的模型
        expensive_models = ['opus', 'sonnet-3']
        is_expensive = any(m in model.lower() for m in expensive_models)

        if not is_expensive or not is_tool_use:
            return None

        # 这是一个简单的工具使用任务，用昂贵模型是浪费
        logging.warning(f'W004 detected: Tool use with expensive model {model}')

        # Haiku 比 Sonnet 便宜约 95%
        estimated_cost_ratio = 0.05

        return WasteAlert(
            warning_type='W004',
            severity='high',
            message=f'为工具选择任务使用了高成本模型 {model}',
            affected_calls=1,
            estimated_wasted_tokens=0,  # 此规则关于成本而非 Token
            estimated_savings_tokens=int(5000 * (1 - estimated_cost_ratio)),  # 假设每次调用约 5000 token
            recommendation='工具选择和参数提取可降级到 claude-3-haiku，成本降低 95%',
        )

    def detect_w005_tool_output(
        self,
        tool_name: str,
        output_size_bytes: int,
        is_included_in_context: bool = True,
    ) -> Optional[WasteAlert]:
        """
        检测 W005：工具结果冗余

        规则：工具返回的 JSON 结果过大（> 5000 字符），
        且该结果被完整包含在后续消息中，造成 Token 浪费

        Args:
            tool_name: 工具名称
            output_size_bytes: 输出大小（字节）
            is_included_in_context: 是否被完整包含在后续上下文中

        Returns:
            WasteAlert 或 None
        """
        threshold = WASTE_THRESHOLDS['W005_tool_output']

        if output_size_bytes < threshold or not is_included_in_context:
            return None

        # 粗略估计 Token 数（1 token ≈ 4 字符）
        estimated_tokens = output_size_bytes // 4

        logger.warning(f'W005 detected: Tool {tool_name} output {output_size_bytes} bytes')

        return WasteAlert(
            warning_type='W005',
            severity='medium',
            message=f'{tool_name} 工具返回 {output_size_bytes} 字符的复杂结果，可精简',
            affected_calls=1,
            estimated_wasted_tokens=estimated_tokens,
            estimated_savings_tokens=int(estimated_tokens * 0.5),  # 保守估计可节省 50%
            recommendation='精简工具输出格式，只返回必要字段；在客户端处理复杂结果',
        )

    def detect_w001_from_breakdown(self, breakdown_result: dict[str, Any]) -> Optional[WasteAlert]:
        """
        从 breakdown 结果中提取 W001 告警

        Args:
            breakdown_result: breakdown.py 返回的结果

        Returns:
            WasteAlert 或 None
        """
        warnings = breakdown_result.get('warnings', [])

        for warning in warnings:
            if warning['type'] == 'W001':
                # 已在 breakdown 阶段检测，这里只是格式转换
                tools_pct = float(
                    breakdown_result['breakdown']['tools_schema']['pct'].rstrip('%')
                )

                return WasteAlert(
                    warning_type='W001',
                    severity='high' if tools_pct > 70 else 'medium',
                    message=warning['message'],
                    affected_calls=1,
                    estimated_wasted_tokens=int(breakdown_result['breakdown']['tools_schema']['tokens'] * 0.5),
                    estimated_savings_tokens=warning['impact_tokens'],
                    recommendation=warning['suggestion'],
                )

        return None

    def detect_w003_from_breakdown(self, breakdown_result: dict[str, Any]) -> Optional[WasteAlert]:
        """
        从 breakdown 结果中提取 W003 告警

        Args:
            breakdown_result: breakdown.py 返回的结果

        Returns:
            WasteAlert 或 None
        """
        warnings = breakdown_result.get('warnings', [])

        for warning in warnings:
            if warning['type'] == 'W003':
                history_pct = float(
                    breakdown_result['breakdown']['history']['pct'].rstrip('%')
                )

                return WasteAlert(
                    warning_type='W003',
                    severity='high' if history_pct > 60 else 'medium',
                    message=warning['message'],
                    affected_calls=1,
                    estimated_wasted_tokens=int(breakdown_result['breakdown']['history']['tokens'] * 0.3),
                    estimated_savings_tokens=warning['impact_tokens'],
                    recommendation=warning['suggestion'],
                )

        return None

    def get_all_detected_alerts(self) -> list[WasteAlert]:
        """获取所有检测到的告警"""
        return list(self.alert_buffer.values())

    def clear_alerts(self):
        """清空告警缓冲"""
        self.alert_buffer.clear()
