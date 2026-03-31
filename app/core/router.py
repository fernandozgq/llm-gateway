"""智能路由模块"""

import random
import time
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from enum import Enum


class BackendStatus(Enum):
    """后端状态"""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    HALF_OPEN = "half_open"


@dataclass
class Backend:
    """后端服务"""
    
    name: str
    url: str
    model: str
    weight: int = 1
    api_key: Optional[str] = None
    
    # 运行时状态
    status: BackendStatus = BackendStatus.HEALTHY
    current_load: float = 0.0
    failure_count: int = 0
    last_failure_time: Optional[float] = None
    success_count: int = 0
    avg_latency: float = 0.0
    
    def is_available(self) -> bool:
        """检查后端是否可用"""
        if self.status == BackendStatus.UNHEALTHY:
            return False
        return True


class BackendRouter:
    """后端路由器"""
    
    def __init__(self, backends: List[Backend]):
        self.backends = backends
        self._health_scores: Dict[str, float] = {b.name: 1.0 for b in backends}
    
    async def select_backend(
        self,
        model: Optional[str] = None,
        exclude: Optional[List[str]] = None,
    ) -> Backend:
        """
        选择后端
        
        Args:
            model: 指定的模型名称
            exclude: 排除的后端列表
        
        Returns:
            选中的后端
        """
        available = [b for b in self.backends if b.is_available()]
        
        if exclude:
            available = [b for b in available if b.name not in exclude]
        
        if model:
            available = [b for b in available if b.model == model]
        
        if not available:
            raise ValueError("No available backends")
        
        # 基于权重和健康度选择
        weights = [
            b.weight * self._health_scores[b.name] * (1.0 - b.current_load)
            for b in available
        ]
        
        # 如果所有权重都为 0，使用均匀分布
        if sum(weights) == 0:
            weights = [1.0] * len(available)
        
        return random.choices(available, weights=weights)[0]
    
    async def report_success(self, backend_name: str, latency: float):
        """报告请求成功"""
        backend = self._get_backend(backend_name)
        if backend:
            backend.success_count += 1
            backend.failure_count = 0
            backend.status = BackendStatus.HEALTHY
            # 指数移动平均更新延迟
            backend.avg_latency = 0.9 * backend.avg_latency + 0.1 * latency
            self._health_scores[backend_name] = min(1.0, self._health_scores[backend_name] + 0.1)
    
    async def report_failure(self, backend_name: str, error: str):
        """报告请求失败"""
        backend = self._get_backend(backend_name)
        if backend:
            backend.failure_count += 1
            backend.last_failure_time = time.time()
            self._health_scores[backend_name] = max(0.0, self._health_scores[backend_name] - 0.2)
            
            # 连续失败 5 次标记为不健康
            if backend.failure_count >= 5:
                backend.status = BackendStatus.UNHEALTHY
    
    def _get_backend(self, name: str) -> Optional[Backend]:
        """获取后端"""
        for backend in self.backends:
            if backend.name == name:
                return backend
        return None
    
    def get_all_backends(self) -> List[Dict]:
        """获取所有后端信息"""
        return [
            {
                "name": b.name,
                "url": b.url,
                "model": b.model,
                "status": b.status.value,
                "current_load": b.current_load,
                "avg_latency": b.avg_latency,
                "failure_count": b.failure_count,
            }
            for b in self.backends
        ]
    
    def update_load(self, backend_name: str, load: float):
        """更新后端负载"""
        backend = self._get_backend(backend_name)
        if backend:
            backend.current_load = min(1.0, max(0.0, load))
