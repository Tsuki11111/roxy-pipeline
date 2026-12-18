"""DeepSeek prompt cache 命中率实时统计（Redis）。"""

from __future__ import annotations

import json
import logging
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any, Iterator

import redis.asyncio as redis

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_KEY_PREFIX = "roxy:llm:cache"
_RECENT_LIMIT = 20

_episode_id_var: ContextVar[str | None] = ContextVar(
    "llm_metrics_episode_id", default=None
)


@contextmanager
def llm_episode_scope(episode_id: str | None) -> Iterator[None]:
    """把当前异步上下文中的 LLM 调用归属到指定视频期。"""
    token = _episode_id_var.set(episode_id or None)
    try:
        yield
    finally:
        _episode_id_var.reset(token)


def current_llm_episode_id() -> str | None:
    return _episode_id_var.get()


def _as_int(value: object) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        try:
            return int(float(value))
        except ValueError:
            return 0
    return 0


def normalize_cache_usage(usage: dict[str, Any]) -> dict[str, int]:
    prompt_tokens = _as_int(usage.get("prompt_tokens"))
    completion_tokens = _as_int(usage.get("completion_tokens"))
    hit = usage.get("prompt_cache_hit_tokens")
    if hit is None:
        details = usage.get("prompt_tokens_details")
        if isinstance(details, dict):
            hit = details.get("cached_tokens")
    miss = usage.get("prompt_cache_miss_tokens")
    hit_tokens = _as_int(hit)
    if miss is not None:
        miss_tokens = _as_int(miss)
    elif hit is not None and prompt_tokens > 0:
        miss_tokens = max(prompt_tokens - hit_tokens, 0)
    else:
        miss_tokens = 0
    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "cache_hit_tokens": hit_tokens,
        "cache_miss_tokens": miss_tokens,
    }


def cache_hit_rate(hit_tokens: int, miss_tokens: int) -> float | None:
    total = hit_tokens + miss_tokens
    if total <= 0:
        return None
    return hit_tokens / total


def _new_redis():
    settings = get_settings()
    return redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )


async def _close_redis(client: Any) -> None:
    close = getattr(client, "aclose", None) or getattr(client, "close", None)
    if close is None:
        return
    try:
        result = close()
        if hasattr(result, "__await__"):
            await result
    except Exception:
        pass


def _global_keys() -> tuple[str, str]:
    return f"{_KEY_PREFIX}:global", f"{_KEY_PREFIX}:recent"


def _episode_keys(episode_id: str) -> tuple[str, str]:
    return (
        f"{_KEY_PREFIX}:episode:{episode_id}",
        f"{_KEY_PREFIX}:episode:{episode_id}:recent",
    )


async def _write_bucket(
    client: Any,
    stats_key: str,
    recent_key: str,
    entry: dict[str, Any],
    info: dict[str, int],
    now: datetime,
) -> None:
    fields = {
        "calls": 1,
        "prompt_tokens": info["prompt_tokens"],
        "completion_tokens": info["completion_tokens"],
        "cache_hit_tokens": info["cache_hit_tokens"],
        "cache_miss_tokens": info["cache_miss_tokens"],
    }
    for field, amount in fields.items():
        if amount:
            await client.hincrby(stats_key, field, amount)
    await client.hset(stats_key, "updated_at", now.isoformat())
    await client.lpush(recent_key, json.dumps(entry, ensure_ascii=False))
    await client.ltrim(recent_key, 0, _RECENT_LIMIT - 1)


async def record_llm_cache_usage(
    kind: str,
    model: str,
    usage: dict[str, Any],
    *,
    latency_ms: int = 0,
    episode_id: str | None = None,
    client: Any | None = None,
) -> None:
    """记录一次成功的 LLM 调用；Redis 不可用时静默降级。"""
    settings = get_settings()
    if client is None and not getattr(settings, "llm_metrics_enabled", True):
        return
    info = normalize_cache_usage(usage or {})
    resolved_episode = episode_id or current_llm_episode_id()
    now = datetime.now(timezone.utc)
    entry = {
        "created_at": now.isoformat(),
        "kind": kind,
        "model": model or "",
        "prompt_tokens": info["prompt_tokens"],
        "completion_tokens": info["completion_tokens"],
        "cache_hit_tokens": info["cache_hit_tokens"],
        "cache_miss_tokens": info["cache_miss_tokens"],
        "cache_hit_rate": cache_hit_rate(
            info["cache_hit_tokens"], info["cache_miss_tokens"]
        ),
        "latency_ms": int(latency_ms),
        "episode_id": resolved_episode,
    }
    own_client = client is None
    conn = client or _new_redis()
    try:
        global_stats, global_recent = _global_keys()
        await _write_bucket(conn, global_stats, global_recent, entry, info, now)
        if resolved_episode:
            episode_stats, episode_recent = _episode_keys(resolved_episode)
            await _write_bucket(
                conn, episode_stats, episode_recent, entry, info, now
            )
    except Exception as exc:
        logger.debug("llm cache metrics write skipped: %s", exc)
    finally:
        if own_client:
            await _close_redis(conn)


def _parse_recent(raw_items: list[str]) -> list[dict[str, Any]]:
    recent: list[dict[str, Any]] = []
    for raw in raw_items:
        try:
            item = json.loads(raw)
        except (TypeError, ValueError):
            continue
        if isinstance(item, dict):
            recent.append(item)
    return recent


def _stats_from_hash(
    data: dict[str, str],
    recent_raw: list[str],
    *,
    available: bool = True,
) -> dict[str, Any]:
    hit_tokens = _as_int(data.get("cache_hit_tokens"))
    miss_tokens = _as_int(data.get("cache_miss_tokens"))
    recent = _parse_recent(recent_raw)
    recent_hit = sum(_as_int(item.get("cache_hit_tokens")) for item in recent)
    recent_miss = sum(_as_int(item.get("cache_miss_tokens")) for item in recent)
    return {
        "available": available,
        "calls": _as_int(data.get("calls")),
        "prompt_tokens": _as_int(data.get("prompt_tokens")),
        "completion_tokens": _as_int(data.get("completion_tokens")),
        "cache_hit_tokens": hit_tokens,
        "cache_miss_tokens": miss_tokens,
        "cache_hit_rate": cache_hit_rate(hit_tokens, miss_tokens),
        "recent_calls": len(recent),
        "recent_hit_rate": cache_hit_rate(recent_hit, recent_miss),
        "updated_at": data.get("updated_at"),
        "recent": recent,
    }


async def get_cache_metrics(
    episode_id: str, *, client: Any | None = None
) -> dict[str, Any]:
    own_client = client is None
    conn: Any | None = None
    try:
        conn = client or _new_redis()
        global_stats, global_recent = _global_keys()
        episode_stats, episode_recent = _episode_keys(episode_id)
        overall_data = await conn.hgetall(global_stats)
        overall_recent_raw = await conn.lrange(
            global_recent, 0, _RECENT_LIMIT - 1
        )
        episode_data = await conn.hgetall(episode_stats)
        episode_recent_raw = await conn.lrange(
            episode_recent, 0, _RECENT_LIMIT - 1
        )
        return {
            "episode_id": episode_id,
            "episode": _stats_from_hash(
                episode_data, episode_recent_raw, available=True
            ),
            "overall": _stats_from_hash(
                overall_data, overall_recent_raw, available=True
            ),
        }
    except Exception as exc:
        logger.debug("llm cache metrics read skipped: %s", exc)
        return {
            "episode_id": episode_id,
            "episode": _stats_from_hash({}, [], available=False),
            "overall": _stats_from_hash({}, [], available=False),
        }
    finally:
        if own_client and conn is not None:
            await _close_redis(conn)
