from __future__ import annotations

import logging

import pytest

from app.providers.llm import (
    DeepSeekClient,
    LLMTruncatedError,
    extract_json,
    llm_thinking_override,
)


def test_extract_json_repairs_trailing_commas():
    value = extract_json('```json\n{"shots":[{"line_seq":1,},],}\n```')
    assert value["shots"][0]["line_seq"] == 1


def test_extract_json_rejects_non_object():
    with pytest.raises(ValueError):
        extract_json("[1, 2, 3]")


async def test_chat_json_raises_truncated_without_blind_retry(monkeypatch):
    calls = 0

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {
                        "message": {"content": "{}"},
                        "finish_reason": "length",
                    }
                ]
            }

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, *args, **kwargs):
            nonlocal calls
            calls += 1
            return FakeResponse()

    monkeypatch.setattr("app.providers.llm.httpx.AsyncClient", FakeAsyncClient)
    client = DeepSeekClient(
        api_key="test", base_url="http://example.invalid", model="deepseek-flash"
    )
    with pytest.raises(LLMTruncatedError):
        await client.chat_json("system", "user", max_tokens=16384)
    assert calls == 1


async def test_chat_json_logs_cache_usage(monkeypatch, caplog):
    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {"message": {"content": "{}"}, "finish_reason": "stop"}
                ],
                "usage": {
                    "prompt_tokens": 100,
                    "completion_tokens": 20,
                    "prompt_cache_hit_tokens": 64,
                    "prompt_cache_miss_tokens": 36,
                },
            }

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr("app.providers.llm.httpx.AsyncClient", FakeAsyncClient)
    client = DeepSeekClient(
        api_key="test", base_url="http://example.invalid", model="deepseek-flash"
    )
    with caplog.at_level(logging.INFO, logger="app.providers.llm"):
        assert await client.chat_json("system", "user") == {}
    assert "cache_hit_tokens=64" in caplog.text
    assert "cache_miss_tokens=36" in caplog.text
    assert "cache_hit_rate=64.0%" in caplog.text


async def test_chat_json_disables_thinking_by_default(monkeypatch):
    captured: dict = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {"message": {"content": "{}"}, "finish_reason": "stop"}
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            }

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, *args, **kwargs):
            captured.update(kwargs.get("json") or {})
            return FakeResponse()

    monkeypatch.setattr("app.providers.llm.httpx.AsyncClient", FakeAsyncClient)
    client = DeepSeekClient(
        api_key="test", base_url="http://example.invalid", model="deepseek-flash"
    )
    assert await client.chat_json("system", "user") == {}
    assert captured["thinking"] == {"type": "disabled"}
    assert "reasoning_effort" not in captured


async def test_chat_json_sends_reasoning_effort_when_thinking_enabled(monkeypatch):
    captured: dict = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {"message": {"content": "{}"}, "finish_reason": "stop"}
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            }

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, *args, **kwargs):
            captured.update(kwargs.get("json") or {})
            return FakeResponse()

    monkeypatch.setattr("app.providers.llm.httpx.AsyncClient", FakeAsyncClient)
    client = DeepSeekClient(
        api_key="test", base_url="http://example.invalid", model="deepseek-flash"
    )
    client.thinking_enabled = True
    client.reasoning_effort = "low"
    assert await client.chat_json("system", "user") == {}
    assert captured["thinking"] == {"type": "enabled"}
    assert captured["reasoning_effort"] == "low"


async def test_chat_json_thinking_override_is_scoped_per_call(monkeypatch):
    captured: list[dict] = []

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {"message": {"content": "{}"}, "finish_reason": "stop"}
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            }

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, *args, **kwargs):
            captured.append(dict(kwargs.get("json") or {}))
            return FakeResponse()

    monkeypatch.setattr("app.providers.llm.httpx.AsyncClient", FakeAsyncClient)
    client = DeepSeekClient(
        api_key="test", base_url="http://example.invalid", model="deepseek-flash"
    )
    with llm_thinking_override(enabled=True, reasoning_effort="high"):
        await client.chat_json("system", "user")
    await client.chat_json("system", "user")
    assert captured[0]["thinking"] == {"type": "enabled"}
    assert captured[0]["reasoning_effort"] == "high"
    assert captured[1]["thinking"] == {"type": "disabled"}
    assert "reasoning_effort" not in captured[1]
