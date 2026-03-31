# llm-gateway

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

**LLM API 网关** - 高性能、可扩展的大语言模型网关，支持路由、限流、Token 计量、熔断等功能

## ✨ 特性

- 🚀 **高性能异步** - 基于 FastAPI + uvicorn，支持高并发
- 🎯 **智能路由** - 基于模型/负载/延迟的多后端路由
- 🛑 **限流熔断** - 每用户限流、错误率熔断、健康检查
- 💰 **Token 计量** - 精确统计输入/输出 Token，支持计费
- 📊 **实时监控** - Prometheus 指标 + Grafana Dashboard
- 🔐 **API 认证** - API Key 管理、权限控制
- ☁️ **云原生部署** - Docker + Kubernetes + 阿里云 ACK

## 🚀 快速开始

### 本地开发

```bash
git clone https://github.com/YOUR_USERNAME/llm-gateway.git
cd llm-gateway
pip install -r requirements.txt

# 启动网关
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

### Docker Compose 一键启动

```bash
cd deploy
docker-compose up -d
```

### 调用示例

```bash
curl http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{
    "model": "qwen-7b",
    "messages": [{"role": "user", "content": "Hello"}]
  }'
```

## 🏗️ 架构设计

```
┌──────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Client  │────▶│   LLM Gateway    │────▶│  Backend Pool   │
│          │     │  (FastAPI)       │     │                 │
└──────────┘     │  - Router        │     │  ┌───────────┐  │
                 │  - Rate Limit    │     │  │  vllm #1  │  │
                 │  - Circuit Break │     │  ├───────────┤  │
                 │  - Token Counter │     │  │  vllm #2  │  │
                 │  - Metrics       │     │  ├───────────┤  │
                 └──────────────────┘     │  │ llama.cpp │  │
                                          │  └───────────┘  │
                                          └─────────────────┘
```

## 📋 核心功能

### 1. 智能路由

```yaml
backends:
  - name: vllm-qwen-7b
    url: http://vllm-1:8000
    model: qwen-7b
    weight: 10
  - name: vllm-qwen-14b
    url: http://vllm-2:8000
    model: qwen-14b
    weight: 5
  - name: llama-cpu
    url: http://llama:8080
    model: llama-7b
    weight: 3
```

### 2. 限流配置

```yaml
rate_limit:
  enabled: true
  redis_url: redis://localhost:6379
  default_limit: 100/minute
  per_api_key: true
```

### 3. 熔断配置

```yaml
circuit_breaker:
  enabled: true
  failure_threshold: 5
  recovery_timeout: 30s
  half_open_requests: 3
```

## 📊 监控指标

| 指标 | 说明 |
|------|------|
| `llm_gateway_requests_total` | 总请求数 |
| `llm_gateway_request_duration_seconds` | 请求延迟 |
| `llm_gateway_tokens_total` | Token 总数 |
| `llm_gateway_backend_health` | 后端健康状态 |
| `llm_gateway_rate_limit_remaining` | 限流剩余配额 |

## 📁 项目结构

```
llm-gateway/
├── app/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置管理
│   ├── api/
│   │   ├── routes.py        # API 路由
│   │   └── auth.py          # 认证中间件
│   ├── core/
│   │   ├── router.py        # 智能路由
│   │   ├── rate_limiter.py  # 限流器
│   │   ├── circuit_breaker.py # 熔断器
│   │   └── token_counter.py # Token 计量
│   ├── backends/
│   │   ├── base.py          # 后端抽象
│   │   └── vllm_backend.py  # vllm 适配
│   └── metrics/
│       └── collector.py     # 指标收集
├── deploy/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── k8s/
├── tests/
├── docs/
├── requirements.txt
└── README.md
```

## ☁️ 云部署

### 阿里云 ACK

详细部署指南请查看 [deploy/aliyun/README.md](deploy/aliyun/README.md)

```bash
# 部署到阿里云 ACK
kubectl apply -f deploy/k8s/gateway.yaml
kubectl apply -f deploy/k8s/vllm.yaml
kubectl apply -f deploy/k8s/monitoring.yaml
```

## 🔗 相关项目

- [llm-bench](https://github.com/YOUR_USERNAME/llm-bench) - LLM 推理性能基准测试工具

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

## 🤝 Contributing

欢迎提交 Issue 和 PR！请查看 [CONTRIBUTING.md](CONTRIBUTING.md) 了解贡献指南。
