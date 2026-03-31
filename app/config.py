"""配置管理"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List, Dict, Optional


class BackendConfig(BaseSettings):
    """后端服务配置"""
    
    name: str
    url: str
    model: str
    weight: int = 1
    api_key: Optional[str] = None


class RateLimitConfig(BaseSettings):
    """限流配置"""
    
    enabled: bool = True
    redis_url: str = "redis://localhost:6379"
    default_limit: str = "100/minute"
    per_api_key: bool = True


class CircuitBreakerConfig(BaseSettings):
    """熔断配置"""
    
    enabled: bool = True
    failure_threshold: int = 5
    recovery_timeout: int = 30
    half_open_requests: int = 3


class Settings(BaseSettings):
    """网关配置"""
    
    # 服务配置
    host: str = Field(default="0.0.0.0", description="监听地址")
    port: int = Field(default=8080, description="监听端口")
    debug: bool = Field(default=False, description="调试模式")
    
    # 后端配置
    backends: List[Dict[str, str]] = Field(
        default=[
            {"name": "vllm-1", "url": "http://localhost:8000", "model": "qwen-7b", "weight": "1"},
        ],
        description="后端服务列表",
    )
    
    # 限流配置
    rate_limit: RateLimitConfig = Field(default_factory=RateLimitConfig)
    
    # 熔断配置
    circuit_breaker: CircuitBreakerConfig = Field(default_factory=CircuitBreakerConfig)
    
    # Redis 配置
    redis_url: str = Field(default="redis://localhost:6379", description="Redis URL")
    
    # 监控配置
    enable_metrics: bool = Field(default=True, description="启用 Prometheus 指标")
    metrics_path: str = Field(default="/metrics", description="指标端点路径")
    
    # 日志配置
    log_level: str = Field(default="info", description="日志级别")
    log_format: str = Field(default="json", description="日志格式：json, console")
    
    # API Key 配置
    api_keys: Dict[str, str] = Field(
        default={"sk-test-key": "admin"},
        description="API Key 映射 (key -> role)",
    )
    
    class Config:
        env_prefix = "LLM_GATEWAY_"
        env_file = ".env"


settings = Settings()
