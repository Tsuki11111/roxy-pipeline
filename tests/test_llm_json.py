from __future__ import annotations

import pytest

from app.providers.llm import (
    DeepSeekClient,
    LLMTruncatedError,
    extract_json,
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
