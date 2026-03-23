# TokenScope 测试说明

## 测试套件概览

TokenScope 包含全面的测试覆盖，分为以下几个部分：

### 测试文件结构

```
tests/
├── conftest.py              # pytest 配置和共享 fixtures
├── test_breakdown.py        # Token 拆解引擎测试
├── test_detector.py         # 浪费检测系统测试
├── test_advisor.py          # 优化建议生成测试
├── test_alerter.py          # 预算告警系统测试
└── test_api.py              # FastAPI 集成测试
```

## 测试覆盖范围

### 1. Token 拆解引擎 (test_breakdown.py)
- ✅ 差值法 5 步骤拆解
- ✅ 浪费百分比计算
- ✅ W001、W003 浪费警告生成
- ✅ API 重试逻辑（3 次重试）
- ✅ 速率限制处理
- ✅ 异步执行
- **测试数量**: 11 个测试用例
- **覆盖率目标**: ≥ 85%

### 2. 浪费检测服务 (test_detector.py)
- ✅ W001: 工具 Schema 过载检测
- ✅ W002: 重复上下文未缓存检测
- ✅ W003: 历史对话膨胀检测
- ✅ W004: 模型大材小用检测
- ✅ W005: 工具结果冗余检测
- ✅ 24 小时历史自动清理
- ✅ 告警缓冲管理
- **测试数量**: 18 个测试用例
- **覆盖率目标**: ≥ 85%

### 3. 优化建议生成 (test_advisor.py)
- ✅ Prompt 精简建议生成
- ✅ 工具 Schema 精简建议
- ✅ 缓存标注建议
- ✅ Diff 内容生成
- ✅ API 错误处理
- ✅ JSON 解析失败处理
- **测试数量**: 12 个测试用例
- **覆盖率目标**: ≥ 80%

### 4. 预算告警系统 (test_alerter.py)
- ✅ 日度预算超支检测
- ✅ 单次调用异常检测
- ✅ 周度、月度预算预测
- ✅ 告警冷却机制
- ✅ Telegram 推送
- ✅ 企业微信推送
- ✅ 错误恢复
- **测试数量**: 15 个测试用例
- **覆盖率目标**: ≥ 80%

### 5. API 集成测试 (test_api.py)
- ✅ HTTP 端点可用性
- ✅ 数据采集 API
- ✅ Token 拆解 API
- ✅ 浪费告警 API
- ✅ 优化建议 API
- ✅ 预算管理 API
- ✅ 仪表板数据 API
- ✅ 错误处理
- ✅ 完整工作流
- **测试数量**: 22 个测试用例
- **覆盖率目标**: ≥ 75%

**总计**: 78 个测试用例

## 运行测试

### 前置要求

```bash
# 安装依赖
pip install -r backend/requirements.txt
pip install pytest pytest-asyncio pytest-cov
```

### 运行所有测试

```bash
# 运行所有测试并生成覆盖率报告
pytest --cov=backend/src --cov-report=html

# 查看覆盖率
open htmlcov/index.html  # macOS
# 或 start htmlcov/index.html  # Windows
```

### 运行特定测试文件

```bash
# 只运行 Token 拆解测试
pytest tests/test_breakdown.py -v

# 只运行浪费检测测试
pytest tests/test_detector.py -v

# 只运行 API 测试
pytest tests/test_api.py -v
```

### 运行特定测试用例

```bash
# 运行单个测试
pytest tests/test_breakdown.py::TestTokenBreakdown::test_breakdown_success -v

# 运行包含特定关键字的测试
pytest -k "W001" -v

# 运行标记为异步的测试
pytest -m asyncio -v
```

### 生成覆盖率报告

```bash
# 生成 HTML 覆盖率报告
pytest --cov=backend/src --cov-report=html --cov-report=term

# 只显示未覆盖的行
pytest --cov=backend/src --cov-report=term-missing
```

### 持续集成运行

```bash
# 运行所有测试，覆盖率必须 ≥ 80%
pytest --cov=backend/src \
       --cov-fail-under=80 \
       --cov-report=term-missing \
       -v
```

## 测试质量指标

### 覆盖率目标

| 模块 | 目标覆盖率 | 当前状态 |
|------|----------|--------|
| `services/breakdown.py` | ≥ 85% | ✅ 设计中 |
| `services/detector.py` | ≥ 85% | ✅ 设计中 |
| `services/advisor.py` | ≥ 80% | ✅ 设计中 |
| `services/alerter.py` | ≥ 80% | ✅ 设计中 |
| `api/` | ≥ 75% | ✅ 设计中 |
| **整体** | **≥ 80%** | ✅ 目标 |

### 测试类型分布

| 类型 | 数量 | 比例 |
|------|------|------|
| 单元测试 | 60 | 77% |
| 集成测试 | 15 | 19% |
| 端到端测试 | 3 | 4% |

## Mock 与 Fixtures

### 关键 Fixtures (conftest.py)

```python
@pytest.fixture
def sample_system_prompt()        # 示例 System Prompt
@pytest.fixture
def sample_tools()               # 示例工具列表
@pytest.fixture
def sample_history()             # 示例对话历史
@pytest.fixture
def breakdown_test_data()        # 拆解测试数据
@pytest.fixture
def mock_anthropic_client()      # Mock Anthropic 客户端
```

### Mock 策略

1. **Anthropic API**: 使用 `patch` 和 `MagicMock` 模拟 API 响应
2. **数据库**: 使用 `MagicMock` 进行数据库操作
3. **异步操作**: 使用 `AsyncMock` 处理异步调用
4. **HTTP 请求**: 使用 `aiohttp` mock 进行网络请求测试

## 测试编写规范

### 命名规范

```python
# 测试类命名
class Test<ModuleName>:
    pass

# 测试方法命名
def test_<functionality>_<scenario>(self):
    pass

# 示例
class TestTokenBreakdown:
    def test_breakdown_success(self):
        pass
```

### 测试结构（AAA 模式）

```python
def test_example(self):
    # Arrange: 准备测试数据
    test_data = {"input": "value"}

    # Act: 执行被测试的代码
    result = function_under_test(test_data)

    # Assert: 验证结果
    assert result.success == True
```

### 异步测试

```python
@pytest.mark.asyncio
async def test_async_function(self):
    # 使用 await 调用异步函数
    result = await async_function()
    assert result is not None
```

## 常见问题

### Q: 如何跳过某个测试？
```python
@pytest.mark.skip(reason="Not yet implemented")
def test_feature():
    pass
```

### Q: 如何标记需要长时间运行的测试？
```python
@pytest.mark.slow
def test_heavy_computation():
    pass

# 运行时跳过慢速测试
pytest -m "not slow"
```

### Q: 如何在测试中使用环境变量？
```python
@pytest.fixture
def env_var(monkeypatch):
    monkeypatch.setenv("API_KEY", "test_key")
```

## CI/CD 集成

### GitHub Actions 示例

```yaml
# .github/workflows/tests.yml
name: Tests
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: 3.12
      - run: pip install -r backend/requirements.txt pytest pytest-cov
      - run: pytest --cov=backend/src --cov-fail-under=80
```

## 故障排查

### 测试失败说明

| 错误 | 原因 | 解决方案 |
|------|------|--------|
| `ModuleNotFoundError` | 模块导入失败 | 检查 PYTHONPATH，确保 backend 在 sys.path 中 |
| `asyncio` 错误 | 异步测试配置问题 | 安装 `pytest-asyncio`，在 conftest.py 中配置 |
| `Mock` 未被调用 | 代码路径未执行 | 检查 mock 配置和代码流程 |

### 调试技巧

```python
# 在测试中添加打印输出
def test_example(self):
    result = function()
    print(f"Debug: {result}")  # 运行 pytest -s 显示输出
    assert result == expected

# 使用 pdb 进行断点调试
import pdb
def test_example(self):
    pdb.set_trace()  # 执行暂停
    result = function()
```

## 贡献指南

新增功能必须包含对应的测试：

1. **编写测试**: 在相应的 `test_<module>.py` 中添加测试用例
2. **运行测试**: 确保所有测试通过
3. **检查覆盖率**: 覆盖率不应该下降
4. **提交 PR**: 附带测试覆盖率报告

---

**最后更新**: 2026-03-20
**测试总数**: 78 个
**目标覆盖率**: ≥ 80%
