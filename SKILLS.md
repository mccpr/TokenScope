# SKILLS.md — 工具调用技能描述（约 600 Token）
> 能用 CLI 就不用 MCP，节省上下文

## CLI 工具（直接调用）

### Anthropic count_tokens API
```bash
curl https://api.anthropic.com/v1/messages/count_tokens \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "content-type: application/json" \
  -H "anthropic-version: 2023-06-01" \
  -d '{"model":"claude-sonnet-4-6","messages":[{"role":"user","content":"test"}]}'
# 返回：{"input_tokens": N}
# 注意：免费调用，独立速率限制，不影响正式配额
```

### TimescaleDB 查询
```bash
psql $DATABASE_URL -c "SELECT date_trunc('hour', created_at) as hour,
  SUM(cost_usd) as cost FROM raw_events
  WHERE created_at > NOW() - INTERVAL '24 hours'
  GROUP BY hour ORDER BY hour;"
```

### Redis 实时数据
```bash
redis-cli -u $REDIS_URL GET "tokenscope:realtime:main:today_cost"
redis-cli -u $REDIS_URL PUBLISH "tokenscope:ws:updates" '{"type":"cost_update"}'
```

### Celery 任务管理
```bash
celery -A backend.workers inspect active     # 查看活跃任务
celery -A backend.workers purge              # 清空任务队列
```

### OpenClaw Plugin 安装
```bash
openclaw plugins install ./plugin            # 安装本地 Plugin
openclaw plugins list                        # 查看已安装 Plugin
openclaw daemon restart                      # 重启 Gateway 使 Plugin 生效
```

### Docker 操作
```bash
docker-compose up -d                         # 启动所有服务
docker-compose logs -f backend               # 查看后端日志
docker-compose logs -f worker                # 查看 Celery Worker 日志
docker-compose restart worker                # 重启 Worker
```

### 测试
```bash
pytest backend/tests/ -v --cov=backend/src --cov-report=term-missing
```
