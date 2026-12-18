from __future__ import annotations

from app.providers.llm_metrics import (
    get_cache_metrics,
    llm_episode_scope,
    normalize_cache_usage,
    record_llm_cache_usage,
)


class FakeRedis:
    def __init__(self):
        self.hashes: dict[str, dict[str, str]] = {}
        self.lists: dict[str, list[str]] = {}

    async def hincrby(self, key: str, field: str, amount: int = 1) -> int:
        bucket = self.hashes.setdefault(key, {})
        value = int(bucket.get(field, "0")) + amount
        bucket[field] = str(value)
        return value

    async def hset(self, key: str, field: str, value: str) -> int:
        self.hashes.setdefault(key, {})[field] = value
        return 1

    async def lpush(self, key: str, value: str) -> int:
        bucket = self.lists.setdefault(key, [])
        bucket.insert(0, value)
        return len(bucket)

    async def ltrim(self, key: str, start: int, end: int) -> None:
        self.lists[key] = self.lists.get(key, [])[start : end + 1]

    async def hgetall(self, key: str) -> dict[str, str]:
        return dict(self.hashes.get(key, {}))

    async def lrange(self, key: str, start: int, end: int) -> list[str]:
        return list(self.lists.get(key, [])[start : end + 1])


def test_normalize_cache_usage_handles_deepseek_and_openai_fields():
    deepseek = normalize_cache_usage(
        {
            "prompt_tokens": 100,
            "completion_tokens": 20,
            "prompt_cache_hit_tokens": 64,
            "prompt_cache_miss_tokens": 36,
        }
    )
    assert deepseek == {
        "prompt_tokens": 100,
        "completion_tokens": 20,
        "cache_hit_tokens": 64,
        "cache_miss_tokens": 36,
    }
    openai = normalize_cache_usage(
        {
            "prompt_tokens": 100,
            "prompt_tokens_details": {"cached_tokens": 70},
        }
    )
    assert openai["cache_hit_tokens"] == 70
    assert openai["cache_miss_tokens"] == 30
    assert normalize_cache_usage({})["cache_hit_tokens"] == 0


async def test_record_and_read_cache_metrics_by_episode():
    fake = FakeRedis()
    with llm_episode_scope("ep-1"):
        await record_llm_cache_usage(
            "chat",
            "deepseek-flash",
            {
                "prompt_tokens": 100,
                "completion_tokens": 20,
                "prompt_cache_hit_tokens": 64,
                "prompt_cache_miss_tokens": 36,
            },
            latency_ms=120,
            client=fake,
        )
    await record_llm_cache_usage(
        "web_search",
        "deepseek-flash",
        {
            "prompt_tokens": 50,
            "completion_tokens": 10,
            "prompt_cache_hit_tokens": 10,
            "prompt_cache_miss_tokens": 40,
        },
        latency_ms=80,
        client=fake,
    )

    metrics = await get_cache_metrics("ep-1", client=fake)
    episode = metrics["episode"]
    assert episode["available"] is True
    assert episode["calls"] == 1
    assert episode["cache_hit_tokens"] == 64
    assert episode["cache_miss_tokens"] == 36
    assert episode["cache_hit_rate"] == 0.64
    assert episode["recent_calls"] == 1
    assert episode["recent"][0]["kind"] == "chat"
    assert episode["recent"][0]["episode_id"] == "ep-1"

    overall = metrics["overall"]
    assert overall["calls"] == 2
    assert overall["cache_hit_tokens"] == 74
    assert overall["cache_miss_tokens"] == 76
    assert overall["cache_hit_rate"] == 74 / 150
    assert len(overall["recent"]) == 2

    other = await get_cache_metrics("ep-2", client=fake)
    assert other["episode"]["calls"] == 0
    assert other["episode"]["recent"] == []


async def test_episode_cache_metrics_endpoint(client, episode, monkeypatch):
    _, ep = episode
    fake = FakeRedis()
    with llm_episode_scope(ep["id"]):
        await record_llm_cache_usage(
            "chat",
            "deepseek-flash",
            {
                "prompt_tokens": 200,
                "prompt_cache_hit_tokens": 150,
                "prompt_cache_miss_tokens": 50,
            },
            latency_ms=66,
            client=fake,
        )
    monkeypatch.setattr(
        "app.providers.llm_metrics._new_redis", lambda: fake
    )
    response = await client.get(f"/api/v1/episodes/{ep['id']}/cache-metrics")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["episode_id"] == ep["id"]
    assert body["episode"]["calls"] == 1
    assert body["episode"]["cache_hit_rate"] == 0.75
    assert body["episode"]["recent"][0]["latency_ms"] == 66
    assert body["overall"]["calls"] == 1


async def test_episode_cache_metrics_endpoint_degrades_without_redis(
    client, episode, monkeypatch
):
    _, ep = episode

    def _boom():
        raise RuntimeError("redis down")

    monkeypatch.setattr("app.providers.llm_metrics._new_redis", _boom)
    response = await client.get(f"/api/v1/episodes/{ep['id']}/cache-metrics")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["episode"]["available"] is False
    assert body["episode"]["calls"] == 0
    assert body["overall"]["available"] is False

    missing = await client.get("/api/v1/episodes/not-found/cache-metrics")
    assert missing.status_code == 404
