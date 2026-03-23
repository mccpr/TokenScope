"""
TokenScope Backend Models
数据库模型定义（SQLAlchemy）
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Boolean, Text, Index
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class LLMCall(Base):
    """LLM 调用记录"""
    __tablename__ = 'llm_calls'

    id = Column(Integer, primary_key=True)
    run_id = Column(String(255), nullable=False, index=True)
    tool_call_id = Column(String(255), nullable=True)
    model = Column(String(100), nullable=False)

    # Token 统计
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    cache_read_tokens = Column(Integer, default=0)
    cache_write_tokens = Column(Integer, default=0)

    # 成本
    estimated_cost_usd = Column(Float, default=0.0)

    # 模糊内容（用于拆解分析）
    system_prompt_length = Column(Integer, default=0)
    tools_count = Column(Integer, default=0)
    history_turns = Column(Integer, default=0)

    # 时间戳
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    duration_ms = Column(Integer, nullable=True)

    # 元数据
    channel = Column(String(50), nullable=True)  # 'telegram', 'wecom', etc.
    agent_id = Column(String(255), nullable=True)

    # 输入输出快照（用于事后分析）
    request_snapshot = Column(JSON, nullable=True)
    response_snapshot = Column(JSON, nullable=True)

    # 索引
    __table_args__ = (
        Index('ix_run_id_model', 'run_id', 'model'),
        Index('ix_started_at', 'started_at'),
    )

class TokenBreakdownRecord(Base):
    """Token 拆解记录"""
    __tablename__ = 'token_breakdowns'

    id = Column(Integer, primary_key=True)
    llm_call_id = Column(Integer, nullable=False)

    # 拆解结果
    total_tokens = Column(Integer, nullable=False)
    base_overhead = Column(Integer, default=0)
    system_prompt_tokens = Column(Integer, default=0)
    tools_schema_tokens = Column(Integer, default=0)
    history_tokens = Column(Integer, default=0)
    user_message_tokens = Column(Integer, default=0)

    # 检测到的浪费警告
    warnings_json = Column(JSON, nullable=True)

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index('ix_llm_call_id', 'llm_call_id'),
        Index('ix_created_at', 'created_at'),
    )

class WasteDetectionAlert(Base):
    """浪费检测告警"""
    __tablename__ = 'waste_detection_alerts'

    id = Column(Integer, primary_key=True)

    # 告警类型
    alert_type = Column(String(10), nullable=False)  # 'W001', 'W002', etc.
    severity = Column(String(20), nullable=False)  # 'critical', 'high', 'medium', 'low'

    # 内容
    message = Column(Text, nullable=False)
    recommendation = Column(Text, nullable=False)

    # 影响范围
    affected_llm_call_ids = Column(JSON, nullable=True)  # 受影响的调用 ID 列表
    estimated_wasted_tokens = Column(Integer, default=0)
    estimated_savings_tokens = Column(Integer, default=0)

    # 状态
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_at = Column(DateTime, nullable=True)

    # 时间戳
    detected_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index('ix_alert_type_severity', 'alert_type', 'severity'),
        Index('ix_detected_at', 'detected_at'),
    )

class OptimizationSuggestion(Base):
    """优化建议"""
    __tablename__ = 'optimization_suggestions'

    id = Column(Integer, primary_key=True)

    # 建议内容
    suggestion_type = Column(String(50), nullable=False)  # 'prompt_simplify', 'tool_schema_simplify', etc.
    title = Column(String(255), nullable=False)
    problem = Column(Text, nullable=False)
    recommendation = Column(Text, nullable=False)

    # 影响评估
    current_tokens = Column(Integer, default=0)
    estimated_tokens_after = Column(Integer, default=0)
    estimated_savings_tokens = Column(Integer, default=0)
    estimated_monthly_savings_usd = Column(Float, default=0.0)

    # 实施信息
    difficulty = Column(String(20), nullable=False)  # 'easy', 'medium', 'hard'
    priority = Column(String(20), nullable=False)  # 'critical', 'high', 'medium', 'low'
    diff_content = Column(Text, nullable=True)
    code_example = Column(Text, nullable=True)

    # 状态
    is_applied = Column(Boolean, default=False)
    applied_at = Column(DateTime, nullable=True)

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index('ix_suggestion_type_priority', 'suggestion_type', 'priority'),
        Index('ix_created_at', 'is_applied', 'created_at'),
    )

class BudgetAlert(Base):
    """预算告警"""
    __tablename__ = 'budget_alerts'

    id = Column(Integer, primary_key=True)

    # 告警内容
    alert_type = Column(String(30), nullable=False)  # 'daily_exceeded', 'weekly_forecast', etc.
    severity = Column(String(20), nullable=False)  # 'critical', 'warning', 'info'
    message = Column(Text, nullable=False)

    # 数值
    current_value_usd = Column(Float, nullable=False)
    threshold_value_usd = Column(Float, nullable=False)
    percentage_exceeded = Column(Float, default=0.0)

    # 建议行动
    recommended_action = Column(Text, nullable=False)

    # 状态
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_at = Column(DateTime, nullable=True)

    # 时间戳
    detected_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index('ix_alert_type_detected', 'alert_type', 'detected_at'),
    )

class ModelUsageStats(Base):
    """模型使用统计（按小时聚合）"""
    __tablename__ = 'model_usage_stats'

    id = Column(Integer, primary_key=True)

    # 时间分割
    hour_start = Column(DateTime, nullable=False, unique=True)
    model = Column(String(100), nullable=False)

    # 统计数据
    call_count = Column(Integer, default=0)
    total_input_tokens = Column(Integer, default=0)
    total_output_tokens = Column(Integer, default=0)
    total_cost_usd = Column(Float, default=0.0)

    avg_input_tokens = Column(Float, default=0.0)
    avg_output_tokens = Column(Float, default=0.0)
    avg_cost_usd = Column(Float, default=0.0)

    # 创建时间
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index('ix_hour_start_model', 'hour_start', 'model'),
    )

# 导出所有模型
__all__ = [
    'Base',
    'LLMCall',
    'TokenBreakdownRecord',
    'WasteDetectionAlert',
    'OptimizationSuggestion',
    'BudgetAlert',
    'ModelUsageStats',
]
