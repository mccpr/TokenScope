"""
TokenScope Tests - Waste Detection Service
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from backend.src.services.detector import (
    WasteDetector,
    WasteAlert,
    WASTE_THRESHOLDS,
)

class TestWasteDetector:
    """浪费检测单元测试"""

    def test_detector_initialization(self):
        """测试检测器初始化"""
        detector = WasteDetector()
        assert detector.system_prompt_history == {}
        assert detector.model_usage_history == []
        assert detector.alert_buffer == {}

    def test_detect_w002_first_occurrence(self):
        """测试 W002 检测 - 首次出现"""
        detector = WasteDetector()

        system_prompt = "You are a helpful assistant."
        alert = detector.detect_w002_cache_miss(
            system_prompt=system_prompt,
            cache_control=None,
            run_id='run_001',
        )

        # 首次出现不应该触发告警
        assert alert is None

        # 历史记录应该已保存
        assert system_prompt in detector.system_prompt_history
        assert len(detector.system_prompt_history[system_prompt]) == 1

    def test_detect_w002_multiple_without_cache(self):
        """测试 W002 检测 - 多次出现无缓存"""
        detector = WasteDetector()
        system_prompt = "You are a helpful assistant."

        # 调用 3 次，都没有 cache_control
        for i in range(1, 4):
            alert = detector.detect_w002_cache_miss(
                system_prompt=system_prompt,
                cache_control=None,
                run_id=f'run_{i:03d}',
            )

        # 第 3 次应该触发告警
        assert alert is not None
        assert alert.warning_type == 'W002'
        assert alert.severity == 'high'
        assert 'cache' in alert.message.lower()
        assert alert.affected_calls == 3

    def test_detect_w002_with_cache_control(self):
        """测试 W002 检测 - 使用 cache_control 时不触发"""
        detector = WasteDetector()
        system_prompt = "You are a helpful assistant."

        # 多次调用，但第 2 次添加了 cache_control
        detector.detect_w002_cache_miss(system_prompt=system_prompt, cache_control=None, run_id='run_001')
        alert = detector.detect_w002_cache_miss(
            system_prompt=system_prompt,
            cache_control={'type': 'ephemeral'},
            run_id='run_002',
        )
        alert = detector.detect_w002_cache_miss(system_prompt=system_prompt, cache_control=None, run_id='run_003')

        # 不应该触发告警
        assert alert is None

    def test_detect_w002_24hour_cleanup(self):
        """测试 W002 检测 - 24 小时后清理历史"""
        detector = WasteDetector()
        system_prompt = "You are a helpful assistant."

        # 添加一条旧记录（超过 24 小时）
        old_timestamp = datetime.now() - timedelta(hours=25)
        detector.system_prompt_history[system_prompt].append({
            'timestamp': old_timestamp,
            'has_cache_control': False,
            'run_id': 'old_run',
        })

        # 添加新记录
        for i in range(1, 4):
            detector.detect_w002_cache_miss(
                system_prompt=system_prompt,
                cache_control=None,
                run_id=f'new_run_{i}',
            )

        # 旧记录应该被清理
        assert len(detector.system_prompt_history[system_prompt]) == 3
        assert all(
            e['timestamp'] > datetime.now() - timedelta(hours=24)
            for e in detector.system_prompt_history[system_prompt]
        )

    def test_detect_w004_tool_use_with_expensive_model(self):
        """测试 W004 检测 - 工具使用时用昂贵模型"""
        detector = WasteDetector()

        alert = detector.detect_w004_model_waste(
            model='claude-3-opus-20250219',
            task_type='tool_selection',
            is_tool_use=True,
            run_id='run_001',
        )

        assert alert is not None
        assert alert.warning_type == 'W004'
        assert 'opus' in alert.message.lower()
        assert 'haiku' in alert.recommendation.lower()

    def test_detect_w004_non_tool_use(self):
        """测试 W004 检测 - 非工具使用时不触发"""
        detector = WasteDetector()

        alert = detector.detect_w004_model_waste(
            model='claude-3-opus-20250219',
            task_type='general_qa',
            is_tool_use=False,
            run_id='run_001',
        )

        # 不是工具使用的任务，不触发
        assert alert is None

    def test_detect_w004_cheap_model(self):
        """测试 W004 检测 - 廉价模型不触发"""
        detector = WasteDetector()

        alert = detector.detect_w004_model_waste(
            model='claude-3-haiku-20240307',
            task_type='tool_selection',
            is_tool_use=True,
            run_id='run_001',
        )

        # 用 Haiku 做工具选择是正确的，不应该触发
        assert alert is None

    def test_detect_w005_tool_output_large(self):
        """测试 W005 检测 - 大型工具输出"""
        detector = WasteDetector()

        # 输出 > 5000 字符
        alert = detector.detect_w005_tool_output(
            tool_name='database_query',
            output_size_bytes=10000,
            is_included_in_context=True,
        )

        assert alert is not None
        assert alert.warning_type == 'W005'
        assert 'database_query' in alert.message
        assert alert.estimated_wasted_tokens > 0

    def test_detect_w005_small_output(self):
        """测试 W005 检测 - 小型输出不触发"""
        detector = WasteDetector()

        alert = detector.detect_w005_tool_output(
            tool_name='simple_tool',
            output_size_bytes=1000,
            is_included_in_context=True,
        )

        # 输出太小，不触发
        assert alert is None

    def test_detect_w005_not_in_context(self):
        """测试 W005 检测 - 输出未被包含在上下文中"""
        detector = WasteDetector()

        # 输出很大但未被包含在上下文中
        alert = detector.detect_w005_tool_output(
            tool_name='external_api',
            output_size_bytes=10000,
            is_included_in_context=False,
        )

        # 不被包含在上下文中，不触发
        assert alert is None

    def test_detect_w001_from_breakdown(self):
        """测试从 breakdown 结果中提取 W001"""
        detector = WasteDetector()

        breakdown_result = {
            'breakdown': {
                'tools_schema': {'tokens': 7000, 'pct': '70%'},
            },
            'warnings': [
                {
                    'type': 'W001',
                    'message': '工具描述占总 Token 的 70%，超过阈值 50%',
                    'impact_tokens': 3500,
                }
            ]
        }

        alert = detector.detect_w001_from_breakdown(breakdown_result)

        assert alert is not None
        assert alert.warning_type == 'W001'
        assert alert.severity == 'high'
        assert alert.estimated_savings_tokens == 3500

    def test_detect_w003_from_breakdown(self):
        """测试从 breakdown 结果中提取 W003"""
        detector = WasteDetector()

        breakdown_result = {
            'breakdown': {
                'history': {'tokens': 4200, 'pct': '50%'},
            },
            'warnings': [
                {
                    'type': 'W003',
                    'message': '历史对话占总 Token 的 50%，超过阈值 40%',
                    'impact_tokens': 1260,
                }
            ]
        }

        alert = detector.detect_w003_from_breakdown(breakdown_result)

        assert alert is not None
        assert alert.warning_type == 'W003'

    def test_alert_to_dict(self):
        """测试告警序列化"""
        alert = WasteAlert(
            warning_type='W001',
            severity='high',
            message='Test warning',
            affected_calls=5,
            estimated_wasted_tokens=1000,
            estimated_savings_tokens=500,
            recommendation='Test recommendation',
        )

        alert_dict = alert.to_dict()

        assert alert_dict['warning_type'] == 'W001'
        assert alert_dict['severity'] == 'high'
        assert alert_dict['message'] == 'Test warning'
        assert alert_dict['affected_calls'] == 5
        assert 'detected_at' in alert_dict

class TestWasteDetectorIntegration:
    """浪费检测集成测试"""

    def test_multiple_alerts_buffering(self):
        """测试多个告警的缓冲"""
        detector = WasteDetector()

        # 生成多个告警
        for i in range(5):
            detector.detect_w002_cache_miss(
                system_prompt=f'prompt_{i}',
                cache_control=None,
                run_id=f'run_{i}_1',
            )
            detector.detect_w002_cache_miss(
                system_prompt=f'prompt_{i}',
                cache_control=None,
                run_id=f'run_{i}_2',
            )
            detector.detect_w002_cache_miss(
                system_prompt=f'prompt_{i}',
                cache_control=None,
                run_id=f'run_{i}_3',
            )

        # 所有告警都应该被生成
        assert len(detector.system_prompt_history) == 5

    def test_clear_alerts(self):
        """测试清空告警缓冲"""
        detector = WasteDetector()

        alert = WasteAlert(
            warning_type='W001',
            severity='high',
            message='Test',
            affected_calls=1,
            estimated_wasted_tokens=100,
            estimated_savings_tokens=50,
            recommendation='Test',
        )

        detector.alert_buffer['alert_1'] = alert
        assert len(detector.alert_buffer) == 1

        detector.clear_alerts()
        assert len(detector.alert_buffer) == 0

    def test_get_all_detected_alerts(self):
        """测试获取所有检测到的告警"""
        detector = WasteDetector()

        # 添加测试告警
        for i in range(3):
            alert = WasteAlert(
                warning_type=f'W00{i+1}',
                severity='high',
                message=f'Test alert {i+1}',
                affected_calls=1,
                estimated_wasted_tokens=100,
                estimated_savings_tokens=50,
                recommendation='Test',
            )
            detector.alert_buffer[f'alert_{i+1}'] = alert

        alerts = detector.get_all_detected_alerts()

        assert len(alerts) == 3
        assert all(isinstance(a, WasteAlert) for a in alerts)
