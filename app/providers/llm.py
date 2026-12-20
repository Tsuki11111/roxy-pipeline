"""LLM Provider 与 JSON 调用封装。"""

from __future__ import annotations

import asyncio
import base64
import io
import json
import logging
import re
import time
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Protocol

import httpx
from json_repair import repair_json
from PIL import Image

from app.core.config import get_settings, normalize_provider_id
from app.providers.llm_metrics import record_llm_cache_usage

logger = logging.getLogger(__name__)

_PROVIDER_ENV: dict[str, tuple[str, str, str, str]] = {
    "deepseek": (
        "DEEPSEEK_API_KEY",
        "DEEPSEEK_BASE_URL",
        "DEEPSEEK_MODEL",
        "DeepSeek",
    ),
    "ark": ("ARK_API_KEY", "ARK_BASE_URL", "ARK_MODEL_STRONG", "火山方舟"),
    "openai_compatible": (
        "CUSTOM_LLM_API_KEY",
        "CUSTOM_LLM_BASE_URL",
        "CUSTOM_LLM_MODEL",
        "OpenAI 兼容服务",
    ),
}


class LLMError(RuntimeError):
    pass


class LLMTruncatedError(LLMError):
    """模型输出触达 max_tokens 被截断；调用方应带着精简提示再试。"""


_thinking_override: ContextVar[tuple[bool, str | None] | None] = ContextVar(
    "llm_thinking_override", default=None
)


@contextmanager
def llm_thinking_override(*, enabled: bool, reasoning_effort: str | None = None):
    """单次调用级思考模式覆盖，并发协程之间互不影响。"""
    token = _thinking_override.set((enabled, reasoning_effort))
    try:
        yield
    finally:
        _thinking_override.reset(token)


def current_thinking_override() -> tuple[bool, str | None] | None:
    return _thinking_override.get()


class LLMClient(Protocol):
    async def chat_json(
        self,
        system: str,
        user: str,
        *,
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> dict:
        ...

    async def chat_web_search_json(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 4096,
        timeout_s: float | None = None,
    ) -> dict:
        ...

    async def chat_vision_json(
        self,
        system: str,
        user: str,
        image_paths: list[Path],
        *,
        temperature: float = 0.1,
        max_tokens: int = 2000,
        timeout_s: float | None = None,
    ) -> dict:
        ...


def extract_json(content: str) -> dict:
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

    candidate = text
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        candidate = text[start : end + 1]

    try:
        value = json.loads(candidate)
    except json.JSONDecodeError:
        value = repair_json(candidate, return_objects=True)

    if not isinstance(value, dict):
        raise ValueError("LLM response is not a JSON object")
    return value


def _cache_usage(usage: dict) -> tuple[object, object, str]:
    hit = usage.get("prompt_cache_hit_tokens")
    miss = usage.get("prompt_cache_miss_tokens")
    if hit is None:
        details = usage.get("prompt_tokens_details")
        if isinstance(details, dict):
            hit = details.get("cached_tokens")
    hit_n = hit if isinstance(hit, (int, float)) else None
    miss_n = miss if isinstance(miss, (int, float)) else None
    rate = "n/a"
    if hit_n is not None and miss_n is not None and (hit_n + miss_n) > 0:
        rate = f"{hit_n / (hit_n + miss_n):.1%}"
    elif (
        hit_n is not None
        and isinstance(usage.get("prompt_tokens"), (int, float))
        and usage["prompt_tokens"] > 0
    ):
        rate = f"{hit_n / usage['prompt_tokens']:.1%}"
    return hit, miss, rate


def image_data_url(path: Path, max_side: int = 1280) -> str:
    with Image.open(path) as image:
        image = image.convert("RGB")
        image.thumbnail((max_side, max_side))
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=85)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


class DeepSeekClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout_s: float | None = None,
        *,
        provider: str = "deepseek",
    ):
        settings = get_settings()
        self.provider = normalize_provider_id(provider)
        if self.provider not in _PROVIDER_ENV:
            raise LLMError(f"unsupported LLM_PROVIDER: {provider}")
        key_env, url_env, model_env, label = _PROVIDER_ENV[self.provider]
        self._key_env = key_env
        self._url_env = url_env
        self._model_env = model_env
        self.label = label
        if self.provider == "deepseek":
            default_key = settings.deepseek_api_key
            default_url = settings.deepseek_base_url
            default_model = settings.deepseek_model
        elif self.provider == "ark":
            default_key = settings.ark_api_key
            default_url = settings.ark_base_url
            default_model = settings.ark_model_strong
        else:
            default_key = settings.custom_llm_api_key
            default_url = settings.custom_llm_base_url
            default_model = settings.custom_llm_model
        self.api_key = default_key if api_key is None else api_key
        self.base_url = (default_url if base_url is None else base_url).rstrip("/")
        self.model = default_model if model is None else model
        self.timeout_s = timeout_s or settings.llm_timeout_s
        self.supports_web_search = self.provider == "deepseek"
        if self.provider == "deepseek":
            self.thinking_enabled = bool(settings.deepseek_thinking_enabled)
            self.reasoning_effort = settings.deepseek_reasoning_effort or None
        else:
            self.thinking_enabled = False
            self.reasoning_effort = None

    def _check_config(self) -> None:
        if not self.base_url:
            raise LLMError(f"{self._url_env} 未配置")
        if not self.model:
            raise LLMError(f"{self._model_env} 未配置")
        if not self.api_key and self.provider != "openai_compatible":
            raise LLMError(f"{self._key_env} 未配置")

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _thinking_param(self) -> dict:
        if self.provider != "deepseek":
            return {}
        override = _thinking_override.get()
        if override is not None:
            thinking_enabled, reasoning_effort = override
        else:
            thinking_enabled = self.thinking_enabled
            reasoning_effort = self.reasoning_effort
        param: dict = {
            "thinking": {
                "type": "enabled" if thinking_enabled else "disabled"
            }
        }
        if thinking_enabled and reasoning_effort:
            param["reasoning_effort"] = reasoning_effort
        return param

    async def chat_json(
        self,
        system: str,
        user: str,
        *,
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> dict:
        self._check_config()

        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
            **self._thinking_param(),
        }
        if self.provider == "deepseek":
            payload["response_format"] = {"type": "json_object"}
        headers = self._headers()

        last_error: Exception | None = None
        for attempt in range(3):
            started = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=self.timeout_s) as client:
                    response = await client.post(url, headers=headers, json=payload)
            except httpx.TransportError as exc:
                last_error = exc
                if attempt == 2:
                    break
                await asyncio.sleep(2**attempt)
                continue

            if response.status_code in {401, 403}:
                raise LLMError(
                    f"{self.label} auth failed ({response.status_code}); "
                    f"check {self._key_env}"
                )
            if response.status_code == 429 or response.status_code >= 500:
                last_error = LLMError(
                    f"{self.label} HTTP {response.status_code}: "
                    f"{response.text[:300]}"
                )
                if attempt == 2:
                    break
                await asyncio.sleep(2**attempt)
                continue
            if response.status_code >= 400:
                raise LLMError(
                    f"{self.label} HTTP {response.status_code}: "
                    f"{response.text[:500]}"
                )

            data = response.json()
            try:
                choice = data["choices"][0]
                content = choice["message"]["content"]
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "LLM returned invalid response (attempt %d): %s",
                    attempt + 1,
                    str(data)[:500],
                )
                if attempt == 2:
                    break
                await asyncio.sleep(1)
                continue
            if choice.get("finish_reason") == "length":
                raise LLMTruncatedError("response truncated by max_tokens")
            try:
                result = extract_json(content)
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "LLM returned invalid JSON (attempt %d): %s",
                    attempt + 1,
                    content[:500],
                )
                if attempt == 2:
                    break
                await asyncio.sleep(1)
                continue

            usage = data.get("usage") or {}
            hit, miss, hit_rate = _cache_usage(usage)
            reasoning_tokens = (
                (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
            )
            latency_ms = int((time.perf_counter() - started) * 1000)
            logger.info(
                "llm model=%s provider=%s latency_ms=%d prompt_tokens=%s "
                "completion_tokens=%s reasoning_tokens=%s cache_hit_tokens=%s "
                "cache_miss_tokens=%s cache_hit_rate=%s",
                self.model,
                self.provider,
                latency_ms,
                usage.get("prompt_tokens"),
                usage.get("completion_tokens"),
                reasoning_tokens,
                hit,
                miss,
                hit_rate,
            )
            await record_llm_cache_usage(
                "chat", self.model, usage, latency_ms=latency_ms
            )
            return result

        raise LLMError(f"{self.label} call failed after retries: {last_error}")

    async def chat_web_search_json(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 4096,
        timeout_s: float | None = None,
    ) -> dict:
        """调用 DeepSeek 服务端联网工具并按 JSON 解析模型回答。

        声明 deepseek_web_search 时 Chat Completions 要求 response_format 为
        text（不能是 json_object），所以这里不带 response_format，由提示词约束
        模型只输出 JSON，再用 extract_json 容错解析。
        """
        if self.provider != "deepseek":
            raise LLMError("联网图片搜索仅支持 DeepSeek 供应商")
        self._check_config()

        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "max_tokens": max_tokens,
            "tools": [{"type": "deepseek_web_search"}],
            "stream": False,
            **self._thinking_param(),
        }
        headers = self._headers()
        timeout = timeout_s or self.timeout_s
        last_error: Exception | None = None
        for attempt in range(3):
            started = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    response = await client.post(url, headers=headers, json=payload)
            except httpx.TransportError as exc:
                last_error = exc
                if attempt == 2:
                    break
                await asyncio.sleep(2**attempt)
                continue

            if response.status_code in {401, 403}:
                raise LLMError(
                    f"{self.label} auth failed ({response.status_code}); "
                    f"check {self._key_env}"
                )
            if response.status_code == 429 or response.status_code >= 500:
                last_error = LLMError(
                    f"{self.label} web search HTTP {response.status_code}: "
                    f"{response.text[:300]}"
                )
                if attempt == 2:
                    break
                await asyncio.sleep(2**attempt)
                continue
            if response.status_code >= 400:
                raise LLMError(
                    f"{self.label} web search HTTP {response.status_code}: "
                    f"{response.text[:500]}"
                )

            data = response.json()
            try:
                if data.get("error"):
                    raise ValueError(f"server error: {data.get('error')}")
                choice = data["choices"][0]
                message = choice["message"]
                content = message.get("content") or ""
                result = extract_json(content)
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "DeepSeek web search returned invalid JSON (attempt %d): %s",
                    attempt + 1,
                    str(data)[:500],
                )
                if attempt == 2:
                    break
                await asyncio.sleep(1)
                continue

            usage = data.get("usage") or {}
            tool_usage = usage.get("server_tool_use") or {}
            hit, miss, hit_rate = _cache_usage(usage)
            latency_ms = int((time.perf_counter() - started) * 1000)
            logger.info(
                "llm-web-search model=%s latency_ms=%d prompt_tokens=%s "
                "completion_tokens=%s cache_hit_tokens=%s cache_miss_tokens=%s "
                "cache_hit_rate=%s tool_search=%s tool_image_search=%s",
                self.model,
                latency_ms,
                usage.get("prompt_tokens"),
                usage.get("completion_tokens"),
                hit,
                miss,
                hit_rate,
                tool_usage.get("tool_search"),
                tool_usage.get("tool_image_search"),
            )
            await record_llm_cache_usage(
                "web_search", self.model, usage, latency_ms=latency_ms
            )
            return result

        raise LLMError(
            f"{self.label} web search call failed after retries: {last_error}"
        )

    async def chat_vision_json(
        self,
        system: str,
        user: str,
        image_paths: list[Path],
        *,
        temperature: float = 0.1,
        max_tokens: int = 2000,
        timeout_s: float | None = None,
    ) -> dict:
        self._check_config()
        if not image_paths:
            raise LLMError("chat_vision_json requires at least one image")
        content: list[dict] = [{"type": "text", "text": user}]
        for path in image_paths:
            if not path.is_file():
                raise LLMError(f"image not found: {path}")
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": image_data_url(path)},
                }
            )
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": content},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
            **self._thinking_param(),
        }
        if self.provider == "deepseek":
            payload["response_format"] = {"type": "json_object"}
        headers = self._headers()
        timeout = timeout_s or self.timeout_s
        last_error: Exception | None = None
        for attempt in range(3):
            started = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    response = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers=headers,
                        json=payload,
                    )
            except httpx.TransportError as exc:
                last_error = exc
                if attempt == 2:
                    break
                await asyncio.sleep(2**attempt)
                continue

            if response.status_code in {401, 403}:
                raise LLMError(
                    f"{self.label} auth failed ({response.status_code}); "
                    f"check {self._key_env}"
                )
            if response.status_code == 429 or response.status_code >= 500:
                last_error = LLMError(
                    f"{self.label} vision HTTP {response.status_code}: "
                    f"{response.text[:300]}"
                )
                if attempt == 2:
                    break
                await asyncio.sleep(2**attempt)
                continue
            if response.status_code >= 400:
                raise LLMError(
                    f"{self.label} vision HTTP {response.status_code}: "
                    f"{response.text[:500]}"
                )

            data = response.json()
            try:
                message = data["choices"][0]["message"]
                result = extract_json(message["content"])
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "%s vision returned invalid JSON (attempt %d): %s",
                    self.label,
                    attempt + 1,
                    str(data)[:500],
                )
                if attempt == 2:
                    break
                await asyncio.sleep(1)
                continue

            usage = data.get("usage") or {}
            hit, miss, hit_rate = _cache_usage(usage)
            latency_ms = int((time.perf_counter() - started) * 1000)
            logger.info(
                "llm-vision model=%s images=%d latency_ms=%d "
                "prompt_tokens=%s completion_tokens=%s cache_hit_tokens=%s "
                "cache_miss_tokens=%s cache_hit_rate=%s",
                self.model,
                len(image_paths),
                latency_ms,
                usage.get("prompt_tokens"),
                usage.get("completion_tokens"),
                hit,
                miss,
                hit_rate,
            )
            await record_llm_cache_usage(
                "vision", self.model, usage, latency_ms=latency_ms
            )
            return result

        raise LLMError(
            f"{self.label} vision call failed after retries: {last_error}"
        )


def build_llm() -> LLMClient:
    settings = get_settings()
    provider = normalize_provider_id(settings.llm_provider)
    if provider not in _PROVIDER_ENV:
        raise LLMError(f"unsupported LLM_PROVIDER: {settings.llm_provider}")
    return DeepSeekClient(provider=provider)
