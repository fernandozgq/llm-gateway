"""熔断器模块"""

import time
from typing import Dict, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum
import asyncio


class CircuitState(Enum):
    """熔断状态"""
    CLOSED = "closed"  # 正常
    OPEN = "open"  # 熔断
    HALF_OPEN = "half_open"  # 半开


@dataclass
class CircuitStats:
    """熔断统计"""
    
    failure_count: int = 0
    success_count: int = 0
    last_failure_time: Optional[float] = None
    last_success_time: Optional[float] = None
    state: CircuitState = CircuitState.CLOSED
    consecutive_failures: int = 0


class CircuitBreaker:
    """熔断器"""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 30,
        half_open_requests: int = 3,
    ):
        """
        Args:
            failure_threshold: 失败阈值
            recovery_timeout: 恢复超时 (秒)
            half_open_requests: 半开状态允许的请求数
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_requests = half_open_requests
        
        self._circuits: Dict[str, CircuitStats] = {}
        self._half_open_counts: Dict[str, int] = {}
        self._locks: Dict[str, asyncio.Lock] = {}
    
    def _get_circuit(self, key: str) -> CircuitStats:
        """获取熔断器状态"""
        if key not in self._circuits:
            self._circuits[key] = CircuitStats()
            self._locks[key] = asyncio.Lock()
        return self._circuits[key]
    
    async def call(
        self,
        key: str,
        func: Callable,
        *args,
        **kwargs,
    ) -> Any:
        """
        通过熔断器调用函数
        
        Args:
            key: 熔断器键
            func: 要调用的函数
            *args, **kwargs: 函数参数
        
        Returns:
            函数调用结果
        
        Raises:
            CircuitOpenError: 熔断器打开
        """
        circuit = self._get_circuit(key)
        lock = self._locks[key]
        
        async with lock:
            if not self._should_allow_request(circuit):
                raise CircuitOpenError(f"Circuit breaker is open for {key}")
        
        try:
            result = await func(*args, **kwargs)
            await self._on_success(key)
            return result
        except Exception as e:
            await self._on_failure(key)
            raise
    
    def _should_allow_request(self, circuit: CircuitStats) -> bool:
        """检查是否允许请求"""
        if circuit.state == CircuitState.CLOSED:
            return True
        
        if circuit.state == CircuitState.OPEN:
            # 检查是否超过恢复超时
            if circuit.last_failure_time is None:
                return True
            
            elapsed = time.time() - circuit.last_failure_time
            if elapsed >= self.recovery_timeout:
                circuit.state = CircuitState.HALF_OPEN
                self._half_open_counts[id(circuit)] = 0
                return True
            return False
        
        if circuit.state == CircuitState.HALF_OPEN:
            # 半开状态只允许有限请求
            count = self._half_open_counts.get(id(circuit), 0)
            if count < self.half_open_requests:
                self._half_open_counts[id(circuit)] = count + 1
                return True
            return False
        
        return False
    
    async def _on_success(self, key: str):
        """成功回调"""
        circuit = self._get_circuit(key)
        circuit.success_count += 1
        circuit.last_success_time = time.time()
        circuit.consecutive_failures = 0
        
        if circuit.state == CircuitState.HALF_OPEN:
            circuit.state = CircuitState.CLOSED
    
    async def _on_failure(self, key: str):
        """失败回调"""
        circuit = self._get_circuit(key)
        circuit.failure_count += 1
        circuit.last_failure_time = time.time()
        circuit.consecutive_failures += 1
        
        if circuit.consecutive_failures >= self.failure_threshold:
            circuit.state = CircuitState.OPEN
    
    def get_state(self, key: str) -> str:
        """获取熔断状态"""
        circuit = self._get_circuit(key)
        return circuit.state.value
    
    def get_stats(self, key: str) -> Dict:
        """获取统计信息"""
        circuit = self._get_circuit(key)
        return {
            "state": circuit.state.value,
            "failure_count": circuit.failure_count,
            "success_count": circuit.success_count,
            "consecutive_failures": circuit.consecutive_failures,
            "last_failure_time": circuit.last_failure_time,
        }


class CircuitOpenError(Exception):
    """熔断器打开异常"""
    pass
