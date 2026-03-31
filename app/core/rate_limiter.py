"""限流器模块"""

import time
from typing import Dict, Optional
from dataclasses import dataclass
import asyncio


@dataclass
class RateLimitResult:
    """限流结果"""
    
    allowed: bool
    remaining: int
    reset_at: float
    retry_after: Optional[float] = None


class TokenBucket:
    """令牌桶算法"""
    
    def __init__(self, rate: float, capacity: int):
        """
        Args:
            rate: 令牌生成速率 (个/秒)
            capacity: 桶容量
        """
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last_update = time.time()
        self._lock = asyncio.Lock()
    
    async def consume(self, tokens: int = 1) -> bool:
        """消耗令牌"""
        async with self._lock:
            now = time.time()
            elapsed = now - self.last_update
            self.last_update = now
            
            # 添加令牌
            self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
            
            # 消耗令牌
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False
    
    def get_remaining(self) -> int:
        """获取剩余令牌"""
        return int(self.tokens)


class RateLimiter:
    """限流器"""
    
    def __init__(self, redis_url: Optional[str] = None):
        self.redis_url = redis_url
        self._buckets: Dict[str, TokenBucket] = {}
        self._redis = None
    
    async def initialize(self):
        """初始化 Redis 连接"""
        if self.redis_url:
            try:
                import aioredis
                self._redis = await aioredis.from_url(self.redis_url)
            except Exception:
                # Redis 不可用，使用内存模式
                pass
    
    async def is_allowed(
        self,
        key: str,
        limit: str = "100/minute",
    ) -> RateLimitResult:
        """
        检查请求是否允许
        
        Args:
            key: 限流键 (如 API Key)
            limit: 限流配置 (如 "100/minute")
        
        Returns:
            限流结果
        """
        # 解析限流配置
        count, period = self._parse_limit(limit)
        rate = count / period
        
        # 获取或创建令牌桶
        if key not in self._buckets:
            self._buckets[key] = TokenBucket(rate=rate, capacity=count)
        
        bucket = self._buckets[key]
        
        # 尝试消耗令牌
        allowed = await bucket.consume(1)
        
        reset_at = time.time() + period
        retry_after = None if allowed else (period - (time.time() % period))
        
        return RateLimitResult(
            allowed=allowed,
            remaining=bucket.get_remaining(),
            reset_at=reset_at,
            retry_after=retry_after,
        )
    
    def _parse_limit(self, limit: str) -> tuple:
        """解析限流字符串"""
        # 支持格式：100/minute, 10/second, 1000/hour
        count_str, period_str = limit.split("/")
        count = int(count_str)
        
        period_map = {
            "second": 1,
            "minute": 60,
            "hour": 3600,
            "day": 86400,
        }
        period = period_map.get(period_str.lower(), 60)
        
        return count, period
    
    async def close(self):
        """关闭连接"""
        if self._redis:
            await self._redis.close()
