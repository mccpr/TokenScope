"""
TokenScope Optimization Advisor Service
使用 Claude Haiku 自动生成可执行的优化建议

优化建议类型：
- Type A: Prompt 精简建议
- Type B: 工具描述精简建议
- Type C: 缓存标注建议
- Type D: 模型路由优化建议
- Type E: 历史压缩建议
"""

import logging
import json
from dataclasses import dataclass, field
from typing import Any, Optional
import anthropic

logger = logging.getLogger(__name__)

@dataclass
class OptimizationSuggestion:
    """优化建议"""
    suggestion_id: str  # 唯一 ID
    suggestion_type: str  # 'prompt_simplify', 'tool_schema_simplify', 'cache_annotation', 'model_routing', 'history_compression'
    title: str  # 简短标题
    problem: str  # 问题描述
    current_tokens: int  # 当前 Token 数
    estimated_tokens_after: int  # 优化后估计 Token 数
    estimated_savings_tokens: int  # 可节省的 Token 数
    estimated_monthly_savings: float  # 月度估计节省金额（美元）
    difficulty: str  # 'easy', 'medium', 'hard'
    priority: str  # 'critical', 'high', 'medium', 'low'
    recommendation: str  # 具体优化建议
    diff_content: Optional[str] = None  # 可执行的 Diff（如果适用）
    code_example: Optional[str] = None  # 代码示例

    def to_dict(self) -> dict[str, Any]:
        return {
            'suggestion_id': self.suggestion_id,
            'suggestion_type': self.suggestion_type,
            'title': self.title,
            'problem': self.problem,
            'current_tokens': self.current_tokens,
            'estimated_tokens_after': self.estimated_tokens_after,
            'estimated_savings_tokens': self.estimated_savings_tokens,
            'estimated_monthly_savings': self.estimated_monthly_savings,
            'difficulty': self.difficulty,
            'priority': self.priority,
            'recommendation': self.recommendation,
            'diff_content': self.diff_content,
            'code_example': self.code_example,
        }

class OptimizationAdvisor:
    """优化建议生成器"""

    def __init__(self, api_key: str):
        """
        初始化服务

        Args:
            api_key: Anthropic API Key
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = 'claude-3-haiku-20240307'  # 必须用 Haiku 控制成本

        # 模型成本参考（美元/百万 tokens）
        self.model_costs = {
            'claude-3-haiku-20240307': 0.8,  # 输入成本
            'claude-3-sonnet-20240229': 3.0,
            'claude-3-opus-20240229': 15.0,
        }

    async def suggest_prompt_simplification(
        self,
        current_prompt: str,
        current_tokens: int,
        daily_calls: int = 100,
        daily_token_cost: float = 3.0,  # 美元
    ) -> Optional[OptimizationSuggestion]:
        """
        生成 Prompt 精简建议

        Args:
            current_prompt: 当前 System Prompt
            current_tokens: 当前 Token 数
            daily_calls: 日均调用次数
            daily_token_cost: 日均成本

        Returns:
            OptimizationSuggestion 或 None
        """
        logger.info('Generating prompt simplification suggestion...')

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                messages=[
                    {
                        'role': 'user',
                        'content': f'''请分析以下 System Prompt 并给出精简版本。

原始 Prompt（{current_tokens} tokens）:
```
{current_prompt}
```

请返回 JSON 格式的精简建议：
{{
  "simplified_prompt": "精简后的 prompt",
  "estimated_tokens": 预计 tokens 数（数字），
  "explanation": "精简的原因和改进说明"
}}

要求：
1. 保持功能完全相同
2. 去除重复表述
3. 使用更简洁的语言
4. 缩短不必要的示例
''',
                    }
                ],
            )

            # 解析 Haiku 的响应
            response_text = message.content[0].text

            # 尝试提取 JSON
            try:
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                json_str = response_text[json_start:json_end]
                result = json.loads(json_str)
            except (json.JSONDecodeError, ValueError):
                logger.error(f'Failed to parse Haiku response: {response_text}')
                return None

            simplified_prompt = result.get('simplified_prompt', '')
            estimated_tokens = result.get('estimated_tokens', current_tokens)
            explanation = result.get('explanation', '')

            # 计算节省
            tokens_saved = current_tokens - estimated_tokens
            monthly_tokens_saved = tokens_saved * daily_calls * 30
            monthly_savings = monthly_tokens_saved * daily_token_cost / (current_tokens * daily_calls * 30) if current_tokens > 0 else 0

            if tokens_saved <= 0:
                logger.info(f'Prompt simplification would not save tokens')
                return None

            # 生成 Diff
            diff_content = self._generate_diff(current_prompt, simplified_prompt)

            suggestion = OptimizationSuggestion(
                suggestion_id=f'ps_{hash(current_prompt) & 0x7fffffff}',
                suggestion_type='prompt_simplify',
                title='精简 System Prompt',
                problem=f'当前 System Prompt 占 {current_tokens} tokens，存在冗余表述',
                current_tokens=current_tokens,
                estimated_tokens_after=estimated_tokens,
                estimated_savings_tokens=tokens_saved,
                estimated_monthly_savings=monthly_savings,
                difficulty='easy',
                priority='high' if tokens_saved > 200 else 'medium',
                recommendation=explanation,
                diff_content=diff_content,
                code_example=f'# 精简后的 Prompt\n"""\n{simplified_prompt}\n"""',
            )

            logger.info(f'Generated prompt simplification: save {tokens_saved} tokens')
            return suggestion

        except anthropic.APIError as e:
            logger.error(f'Failed to generate prompt simplification: {e}')
            return None

    async def suggest_tool_schema_simplification(
        self,
        tools: list[dict],
        current_tokens: int,
        daily_calls: int = 100,
        daily_token_cost: float = 3.0,
    ) -> Optional[OptimizationSuggestion]:
        """
        生成工具 Schema 精简建议

        Args:
            tools: 工具列表
            current_tokens: 当前工具 Schema Token 数
            daily_calls: 日均调用次数
            daily_token_cost: 日均成本

        Returns:
            OptimizationSuggestion 或 None
        """
        logger.info('Generating tool schema simplification suggestion...')

        try:
            # 只展示前 3 个工具的完整定义来保持提示简短
            tools_preview = json.dumps(tools[:3], indent=2, ensure_ascii=False)

            message = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                messages=[
                    {
                        'role': 'user',
                        'content': f'''请分析以下工具定义并给出精简建议。

当前工具 Schema（{current_tokens} tokens）:
```json
{tools_preview}
```

请返回 JSON 格式的精简建议：
{{
  "main_issues": "主要问题列表（数组）",
  "estimated_reduction_pct": 精简比例（数字，0-100），
  "recommendations": "具体建议列表（数组）"
}}

要求：
1. 简化参数描述长度
2. 去除重复的约束说明
3. 合并相似的工具
4. 简化示例
''',
                    }
                ],
            )

            response_text = message.content[0].text

            try:
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                json_str = response_text[json_start:json_end]
                result = json.loads(json_str)
            except (json.JSONDecodeError, ValueError):
                logger.error(f'Failed to parse Haiku response: {response_text}')
                return None

            reduction_pct = result.get('estimated_reduction_pct', 20)
            recommendations = result.get('recommendations', [])
            issues = result.get('main_issues', [])

            tokens_saved = int(current_tokens * reduction_pct / 100)
            monthly_tokens_saved = tokens_saved * daily_calls * 30
            monthly_savings = monthly_tokens_saved * daily_token_cost / (current_tokens * daily_calls * 30) if current_tokens > 0 else 0

            if tokens_saved <= 0:
                return None

            suggestion = OptimizationSuggestion(
                suggestion_id=f'ts_{hash(json.dumps(tools)) & 0x7fffffff}',
                suggestion_type='tool_schema_simplify',
                title='精简工具 Schema 定义',
                problem=f'工具描述占总 Token 的大部分，共 {current_tokens} tokens',
                current_tokens=current_tokens,
                estimated_tokens_after=current_tokens - tokens_saved,
                estimated_savings_tokens=tokens_saved,
                estimated_monthly_savings=monthly_savings,
                difficulty='medium',
                priority='critical' if tokens_saved > 1000 else 'high',
                recommendation='\\n'.join([f'• {r}' for r in recommendations]),
                code_example='工具定义精简示例:\n• 参数描述从 50 字符精简到 15 字符\n• 去除重复的约束说明\n• 合并相似工具',
            )

            logger.info(f'Generated tool schema simplification: save {tokens_saved} tokens')
            return suggestion

        except anthropic.APIError as e:
            logger.error(f'Failed to generate tool schema simplification: {e}')
            return None

    async def suggest_cache_annotation(
        self,
        system_prompt: str,
        usage_frequency: int,
        current_tokens: int,
        daily_calls: int = 100,
    ) -> Optional[OptimizationSuggestion]:
        """
        生成缓存标注建议

        Args:
            system_prompt: System Prompt
            usage_frequency: 该 Prompt 在 24h 内的使用次数
            current_tokens: Prompt Token 数
            daily_calls: 日均调用次数

        Returns:
            OptimizationSuggestion 或 None
        """
        # 只有频繁重复的 Prompt 才值得增加缓存
        if usage_frequency < 3:
            return None

        # 缓存命中时节省 90% 的输入成本
        cache_hit_savings_pct = 0.9
        cached_calls = usage_frequency - 1  # 第一次创建缓存，之后都是命中
        tokens_saved_per_cycle = int(current_tokens * cache_hit_savings_pct * cached_calls)

        # 缓存成本：写入成本是 input 成本的 2.5 倍，读取成本是 0.1 倍
        cache_write_cost_ratio = 2.5
        cache_read_cost_ratio = 0.1
        input_cost_ratio = 1.0

        net_savings_ratio = (
            cache_hit_savings_pct * cached_calls * input_cost_ratio -  # 节省的成本
            cache_write_cost_ratio +  # 缓存创建成本
            cache_read_cost_ratio * cached_calls  # 缓存读取成本
        ) / (input_cost_ratio * usage_frequency)

        if net_savings_ratio <= 0.2:  # 只有节省 20% 以上才推荐
            return None

        monthly_tokens_saved = tokens_saved_per_cycle * (30 // max(1, usage_frequency))
        daily_token_cost = 3.0
        monthly_savings = monthly_tokens_saved * daily_token_cost / (current_tokens * daily_calls * 30)

        code_example = '''# 启用提示缓存（Anthropic Claude）
response = client.messages.create(
    model="claude-3-5-sonnet-20241022",
    max_tokens=1024,
    system=[
        {
            "type": "text",
            "text": system_prompt,
            "cache_control": {"type": "ephemeral"}  # 启用缓存
        },
        # ... tools 和其他内容也可以缓存
    ],
    messages=messages,
)'''

        suggestion = OptimizationSuggestion(
            suggestion_id=f'cache_{hash(system_prompt) & 0x7fffffff}',
            suggestion_type='cache_annotation',
            title='启用提示缓存',
            problem=f'相同 Prompt 在 24h 内重复使用 {usage_frequency} 次，但未启用缓存',
            current_tokens=current_tokens,
            estimated_tokens_after=current_tokens,  # Token 数不变，但成本降低
            estimated_savings_tokens=int(tokens_saved_per_cycle),
            estimated_monthly_savings=monthly_savings,
            difficulty='easy',
            priority='high',
            recommendation=f'在 system_prompt 上添加 cache_control 标注，后续 {cached_calls} 次调用可享受缓冲',
            code_example=code_example,
        )

        logger.info(f'Generated cache annotation: potential savings {net_savings_ratio*100:.1f}%')
        return suggestion

    def _generate_diff(self, original: str, modified: str) -> str:
        """
        生成简单的 Diff 内容

        Args:
            original: 原始文本
            modified: 修改后文本

        Returns:
            Diff 格式字符串
        """
        original_lines = original.split('\\n')
        modified_lines = modified.split('\\n')

        diff_lines = ['--- original', '+++ modified']

        # 简单的贪心 diff 生成
        max_lines = max(len(original_lines), len(modified_lines))
        for i in range(min(10, max_lines)):  # 只展示前 10 行
            if i < len(original_lines):
                diff_lines.append(f'- {original_lines[i]}')
            if i < len(modified_lines):
                diff_lines.append(f'+ {modified_lines[i]}')

        if max_lines > 10:
            diff_lines.append('... (more lines)')

        return '\\n'.join(diff_lines)
