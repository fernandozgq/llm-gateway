# LLM Gateway 文档

## 架构设计

### 核心组件

```
┌─────────────────────────────────────────────────────────┐
│                     LLM Gateway                          │
├─────────────────────────────────────────────────────────┤
│  API Layer (FastAPI)                                    │
│  ├── Authentication (API Key)                           │
│  ├── Rate Limiting (Token Bucket)                       │
│  └── Request Validation                                 │
├─────────────────────────────────────────────────────────┤
│  Core Layer                                              │
│  ├── Router (Weight + Load + Health)                    │
│  ├── Circuit Breaker (Failure Detection)                │
│  └── Token Counter (Usage Tracking)                     │
├─────────────────────────────────────────────────────────┤
│  Backend Layer                                           │
│  ├── vllm Adapter                                       │
│  ├── llama.cpp Adapter                                  │
│  └── TGI Adapter                                        │
└─────────────────────────────────────────────────────────┘
```

## API 参考

### POST /v1/chat/completions

兼容 OpenAI API 格式。

**请求示例**:
```bash
curl http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{
    "model": "qwen-7b",
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": "Hello!"}
    ],
    "max_tokens": 256,
    "temperature": 0.7
  }'
```

**响应示例**:
```json
{
  "id": "chatcmpl-123",
  "object": "chat.completion",
  "created": 1677652288,
  "model": "qwen-7b",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "content": "Hello! How can I help you?"
    }
  }],
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 8,
    "total_tokens": 18
  }
}
```

### GET /backends

列出所有后端服务状态。

**响应示例**:
```json
{
  "backends": [
    {
      "name": "vllm-1",
      "url": "http://vllm-1:8000",
      "model": "qwen-7b",
      "status": "healthy",
      "current_load": 0.3,
      "avg_latency": 0.5
    }
  ]
}
```

### GET /health

健康检查端点。

### GET /metrics

Prometheus 指标端点。

## 配置指南

### 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `LLM_GATEWAY_HOST` | 监听地址 | 0.0.0.0 |
| `LLM_GATEWAY_PORT` | 监听端口 | 8080 |
| `LLM_GATEWAY_REDIS_URL` | Redis URL | redis://localhost:6379 |
| `LLM_GATEWAY_BACKENDS` | 后端配置 (JSON) | 见下方 |
| `LLM_GATEWAY_API_KEYS` | API Key 配置 | {"sk-test": "admin"} |

### 后端配置示例

```json
[
  {
    "name": "vllm-qwen-7b",
    "url": "http://vllm-1:8000",
    "model": "qwen-7b",
    "weight": "10",
    "api_key": ""
  },
  {
    "name": "vllm-qwen-14b",
    "url": "http://vllm-2:8000",
    "model": "qwen-14b",
    "weight": "5",
    "api_key": ""
  },
  {
    "name": "llama-cpu",
    "url": "http://llama:8080",
    "model": "llama-7b",
    "weight": "3",
    "api_key": ""
  }
]
```

## 监控指标

### Prometheus 指标

```
# 请求指标
llm_gateway_requests_total{backend, model, status}
llm_gateway_request_duration_seconds{backend, model, quantile}

# Token 指标
llm_gateway_tokens_total{backend, type="prompt|completion"}
llm_gateway_tokens_per_request{backend, quantile}

# 后端健康
llm_gateway_backend_health{backend}
llm_gateway_backend_load{backend}

# 限流指标
llm_gateway_rate_limit_remaining{api_key}
llm_gateway_rate_limit_exceeded_total{api_key}
```

### Grafana Dashboard

导入 `deploy/grafana/dashboard.json` 获取预置仪表盘。

## 故障排查

### 查看日志

```bash
# 控制台日志
docker logs llm-gateway

# 文件日志 (如果配置)
tail -f /var/log/llm-gateway/app.log
```

### 调试模式

```bash
export LLM_GATEWAY_DEBUG=true
uvicorn app.main:app --reload
```

### 常见问题

**Q: 后端连接失败？**

A: 检查后端服务：
```bash
curl http://backend-url/health
```

**Q: 限流不工作？**

A: 检查 Redis 连接：
```bash
redis-cli ping
```

**Q: 指标不更新？**

A: 检查 Prometheus 配置：
```bash
curl http://localhost:8080/metrics
```
