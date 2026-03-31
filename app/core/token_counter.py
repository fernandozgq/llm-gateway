"""Token 计数器模块"""

from typing import Dict, Optional
from dataclasses import dataclass


@dataclass
class TokenUsage:
    """Token 使用量"""
    
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class TokenCounter:
    """Token 计数器"""
    
    def __init__(self, model: str = "Qwen/Qwen-7B-Chat"):
        """
        Args:
            model: 模型名称或路径
        """
        self.model = model
        self._tokenizer = None
        self._fallback_mode = False
    
    def _get_tokenizer(self):
        """懒加载 tokenizer"""
        if self._tokenizer is None:
            try:
                from transformers import AutoTokenizer
                self._tokenizer = AutoTokenizer.from_pretrained(self.model)
            except Exception:
                # Fallback: 使用 tiktoken
                self._fallback_mode = True
                try:
                    import tiktoken
                    self._tokenizer = tiktoken.get_encoding("cl100k_base")
                except Exception:
                    pass
        return self._tokenizer
    
    def count(self, text: str) -> int:
        """
        计算文本的 Token 数
        
        Args:
            text: 输入文本
        
        Returns:
            Token 数量
        """
        tokenizer = self._get_tokenizer()
        
        if tokenizer is None:
            # 简单估算：中文约 1.5 字符/token, 英文约 4 字符/token
            chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
            other_chars = len(text) - chinese_chars
            return int(chinese_chars / 1.5 + other_chars / 4)
        
        if self._fallback_mode:
            return len(tokenizer.encode(text))
        else:
            return len(tokenizer.encode(text))
    
    def count_messages(self, messages: list) -> int:
        """
        计算消息列表的 Token 数
        
        Args:
            messages: 消息列表 [{"role": "user", "content": "..."}]
        
        Returns:
            Token 数量
        """
        total = 0
        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")
            # 额外计算 role 的 token
            total += self.count(f"{role}: {content}")
        return total
    
    def count_response(self, response: Dict) -> TokenUsage:
        """
        从 API 响应中提取 Token 使用量
        
        Args:
            response: API 响应
        
        Returns:
            TokenUsage 对象
        """
        usage = response.get("usage", {})
        
        return TokenUsage(
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            total_tokens=usage.get("total_tokens", 0),
        )
    
    def estimate_cost(
        self,
        usage: TokenUsage,
        price_per_1k_input: float = 0.0,
        price_per_1k_output: float = 0.0,
    ) -> float:
        """
        估算成本
        
        Args:
            usage: Token 使用量
            price_per_1k_input: 每 1K 输入 Token 价格
            price_per_1k_output: 每 1K 输出 Token 价格
        
        Returns:
            估算成本 (美元)
        """
        input_cost = (usage.prompt_tokens / 1000) * price_per_1k_input
        output_cost = (usage.completion_tokens / 1000) * price_per_1k_output
        return input_cost + output_cost
