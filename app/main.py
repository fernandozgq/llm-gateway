"""FastAPI 主应用"""

from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import time
import logging

from app.config import settings
from app.core.router import BackendRouter, Backend
from app.core.rate_limiter import RateLimiter
from app.core.circuit_breaker import CircuitBreaker, CircuitOpenError
from app.core.token_counter import TokenCounter

# 配置日志
logging.basicConfig(level=settings.log_level.upper())
logger = logging.getLogger(__name__)

# 创建应用
app = FastAPI(
    title="LLM Gateway",
    description="高性能 LLM API 网关",
    version="0.1.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化组件
backends = [
    Backend(
        name=b["name"],
        url=b["url"],
        model=b["model"],
        weight=int(b.get("weight", 1)),
        api_key=b.get("api_key"),
    )
    for b in settings.backends
]

router = BackendRouter(backends)
rate_limiter = RateLimiter(redis_url=settings.redis_url)
circuit_breaker = CircuitBreaker(
    failure_threshold=settings.circuit_breaker.failure_threshold,
    recovery_timeout=settings.circuit_breaker.recovery_timeout,
)
token_counter = TokenCounter()


# 认证依赖
async def verify_api_key(request: Request):
    """验证 API Key"""
    auth_header = request.headers.get("Authorization", "")
    
    if not auth_header.startswith("Bearer "):
        raise HTTPException(401, "Missing or invalid Authorization header")
    
    api_key = auth_header.replace("Bearer ", "")
    
    if api_key not in settings.api_keys:
        raise HTTPException(401, "Invalid API Key")
    
    return api_key


@app.on_event("startup")
async def startup_event():
    """启动事件"""
    logger.info("LLM Gateway 启动中...")
    await rate_limiter.initialize()
    logger.info("LLM Gateway 启动完成")


@app.on_event("shutdown")
async def shutdown_event():
    """关闭事件"""
    await rate_limiter.close()


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.get("/backends")
async def list_backends():
    """列出所有后端"""
    return {"backends": router.get_all_backends()}


@app.post("/v1/chat/completions")
async def chat_completions(
    request: Request,
    api_key: str = Depends(verify_api_key),
):
    """
    聊天完成接口
    
    兼容 OpenAI API 格式
    """
    import httpx
    
    # 1. 限流检查
    limit_result = await rate_limiter.is_allowed(api_key, settings.rate_limit.default_limit)
    if not limit_result.allowed:
        raise HTTPException(
            429,
            "Rate limit exceeded",
            headers={
                "X-RateLimit-Remaining": str(limit_result.remaining),
                "Retry-After": str(int(limit_result.retry_after or 0)),
            },
        )
    
    # 2. 解析请求体
    body = await request.json()
    model = body.get("model", "default")
    messages = body.get("messages", [])
    
    # 3. 选择后端
    try:
        backend = await router.select_backend(model=model)
    except ValueError as e:
        raise HTTPException(503, str(e))
    
    # 4. 熔断检查
    if not circuit_breaker._should_allow_request(
        circuit_breaker._get_circuit(backend.name)
    ):
        raise HTTPException(503, f"Backend {backend.name} is unavailable")
    
    # 5. 转发请求
    start_time = time.time()
    
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{backend.url}/v1/chat/completions",
                json=body,
                headers={
                    "Content-Type": "application/json",
                    **(
                        {"Authorization": f"Bearer {backend.api_key}"}
                        if backend.api_key
                        else {}
                    ),
                },
            )
            response.raise_for_status()
            result = response.json()
        
        # 6. 报告成功
        latency = time.time() - start_time
        await router.report_success(backend.name, latency)
        await circuit_breaker._on_success(backend.name)
        
        # 7. Token 计量
        usage = token_counter.count_response(result)
        logger.info(
            f"请求完成",
            extra={
                "backend": backend.name,
                "model": model,
                "tokens": usage.total_tokens,
                "latency": latency,
            },
        )
        
        return result
        
    except httpx.HTTPError as e:
        # 报告失败
        await router.report_failure(backend.name, str(e))
        await circuit_breaker._on_failure(backend.name)
        logger.error(f"后端请求失败：{e}")
        raise HTTPException(502, f"Backend error: {str(e)}")
    
    except CircuitOpenError as e:
        logger.warning(f"熔断器打开：{e}")
        raise HTTPException(503, str(e))


@app.get("/metrics")
async def get_metrics():
    """Prometheus 指标端点"""
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    
    # 这里可以添加自定义指标收集
    return generate_latest()


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
