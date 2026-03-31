"""Gateway 测试"""

import pytest
from app.core.router import BackendRouter, Backend, BackendStatus


class TestBackendRouter:
    """路由器测试"""

    @pytest.fixture
    def router(self):
        """创建测试路由器"""
        backends = [
            Backend(name="vllm-1", url="http://localhost:8000", model="qwen-7b", weight=10),
            Backend(name="vllm-2", url="http://localhost:8001", model="qwen-7b", weight=5),
        ]
        return BackendRouter(backends)

    @pytest.mark.asyncio
    async def test_select_backend(self, router):
        """测试后端选择"""
        backend = await router.select_backend()
        assert backend is not None
        assert backend.name in ["vllm-1", "vllm-2"]

    @pytest.mark.asyncio
    async def test_select_backend_by_model(self, router):
        """测试按模型选择后端"""
        backend = await router.select_backend(model="qwen-7b")
        assert backend.model == "qwen-7b"

    @pytest.mark.asyncio
    async def test_report_success(self, router):
        """测试成功报告"""
        await router.report_success("vllm-1", latency=0.5)
        backend = router._get_backend("vllm-1")
        assert backend.success_count == 1
        assert backend.failure_count == 0

    @pytest.mark.asyncio
    async def test_report_failure(self, router):
        """测试失败报告"""
        for _ in range(5):
            await router.report_failure("vllm-1", "error")
        
        backend = router._get_backend("vllm-1")
        assert backend.status == BackendStatus.UNHEALTHY


class TestRateLimiter:
    """限流器测试"""

    @pytest.mark.asyncio
    async def test_token_bucket(self):
        """测试令牌桶"""
        from app.core.rate_limiter import TokenBucket
        
        bucket = TokenBucket(rate=10, capacity=100)
        
        # 应该能消耗令牌
        assert await bucket.consume(1) is True
        
        # 检查剩余令牌
        remaining = bucket.get_remaining()
        assert remaining <= 100
