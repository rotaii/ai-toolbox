"""LLM service — 阿里云千问 (DashScope) 为主，兼容OpenAI接口。"""
import httpx
import time
from typing import Optional
from dataclasses import dataclass
from app.core.config import settings


@dataclass
class LLMResponse:
    content: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    model: str
    provider: str
    latency_ms: int


class LLMService:
    """LLM调用服务 — 默认使用千问。"""

    PRICING = {
        "qwen-turbo":  {"input": 0.30,  "output": 0.60},
        "qwen-plus":   {"input": 0.80,  "output": 2.00},
        "qwen-max":    {"input": 2.00,  "output": 6.00},
        "qwen-long":   {"input": 0.50,  "output": 1.00},
        "gpt-4o":      {"input": 2.50,  "output": 10.00},
        "gpt-4o-mini": {"input": 0.15,  "output": 0.60},
    }

    @staticmethod
    def _estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
        pricing = LLMService.PRICING.get(model, {"input": 1.0, "output": 3.0})
        return (prompt_tokens * pricing["input"] + completion_tokens * pricing["output"]) / 1_000_000

    @classmethod
    async def call(
        cls,
        prompt: str,
        system: str = "你是一个有用的助手。",
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """调用LLM — 默认走千问 DashScope。"""
        # 从配置读取默认值
        api_key = api_key or settings.CUSTOM_API_KEY
        base_url = (base_url or settings.CUSTOM_BASE_URL or "https://dashscope.aliyuncs.com/compatible-mode/v1").rstrip("/")
        model = model or settings.DEFAULT_MODEL or "qwen-max"
        temp = temperature if temperature is not None else settings.LLM_TEMPERATURE
        tokens = max_tokens if max_tokens is not None else settings.LLM_MAX_TOKENS

        if not api_key:
            raise ValueError("API Key 未配置，请在 .env 中设置 CUSTOM_API_KEY")

        url = base_url + "/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": temp,
            "max_tokens": tokens,
        }

        start = time.monotonic()
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
        latency = int((time.monotonic() - start) * 1000)

        data = resp.json()
        usage = data.get("usage", {})
        content = data["choices"][0]["message"]["content"]
        pt = usage.get("prompt_tokens", 0)
        ct = usage.get("completion_tokens", 0)

        return LLMResponse(
            content=content,
            prompt_tokens=pt,
            completion_tokens=ct,
            total_tokens=pt + ct,
            model=model,
            provider="qwen",
            latency_ms=latency,
        )
