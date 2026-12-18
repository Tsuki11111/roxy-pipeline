"""渲染任务实时进度（Redis）。"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import redis.asyncio as redis

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_KEY_PREFIX = "roxy:render:progress"
_TTL_SECONDS = 7200


def _key(episode_id: str) -> str:
    return f"{_KEY_PREFIX}:{episode_id}"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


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


def _enabled(client: Any | None) -> bool:
    return client is not None or bool(get_settings().render_progress_enabled)


async def start_render_progress(
    episode_id: str, total: int, *, client: Any | None = None
) -> None:
    if not _enabled(client):
        return
    own_client = client is None
    conn: Any | None = None
    now = _now()
    try:
        conn = client or _new_redis()
        key = _key(episode_id)
        await conn.delete(key)
        await conn.hset(
            key,
            mapping={
                "phase": "rendering",
                "total": str(max(0, total)),
                "completed": "0",
                "failed": "0",
                "skipped": "0",
                "current_seq": "0",
                "current_shot_id": "",
                "current_text": "",
                "started_at": now,
                "updated_at": now,
            },
        )
        await conn.expire(key, _TTL_SECONDS)
    except Exception as exc:
        logger.debug("render progress start skipped: %s", exc)
    finally:
        if own_client and conn is not None:
            await _close_redis(conn)


async def set_render_current(
    episode_id: str,
    seq: int,
    shot_id: str,
    text: str = "",
    *,
    client: Any | None = None,
) -> None:
    if not _enabled(client):
        return
    own_client = client is None
    conn: Any | None = None
    try:
        conn = client or _new_redis()
        key = _key(episode_id)
        await conn.hset(
            key,
            mapping={
                "current_seq": str(seq),
                "current_shot_id": shot_id,
                "current_text": text.strip()[:80],
                "updated_at": _now(),
            },
        )
        await conn.expire(key, _TTL_SECONDS)
    except Exception as exc:
        logger.debug("render progress current skipped: %s", exc)
    finally:
        if own_client and conn is not None:
            await _close_redis(conn)


async def increment_render_progress(
    episode_id: str,
    *,
    skipped: bool = False,
    failed: bool = False,
    client: Any | None = None,
) -> None:
    if not _enabled(client):
        return
    own_client = client is None
    conn: Any | None = None
    try:
        conn = client or _new_redis()
        key = _key(episode_id)
        await conn.hincrby(key, "completed", 1)
        if skipped:
            await conn.hincrby(key, "skipped", 1)
        if failed:
            await conn.hincrby(key, "failed", 1)
        await conn.hset(key, "updated_at", _now())
        await conn.expire(key, _TTL_SECONDS)
    except Exception as exc:
        logger.debug("render progress increment skipped: %s", exc)
    finally:
        if own_client and conn is not None:
            await _close_redis(conn)


async def set_render_phase(
    episode_id: str, phase: str, *, client: Any | None = None
) -> None:
    if not _enabled(client):
        return
    own_client = client is None
    conn: Any | None = None
    try:
        conn = client or _new_redis()
        key = _key(episode_id)
        await conn.hset(key, "phase", phase)
        await conn.hset(key, "updated_at", _now())
        await conn.expire(key, _TTL_SECONDS)
    except Exception as exc:
        logger.debug("render progress phase skipped: %s", exc)
    finally:
        if own_client and conn is not None:
            await _close_redis(conn)


async def get_render_progress(
    episode_id: str, *, client: Any | None = None
) -> dict[str, Any] | None:
    own_client = client is None
    conn: Any | None = None
    try:
        conn = client or _new_redis()
        raw = await conn.hgetall(_key(episode_id))
    except Exception as exc:
        logger.debug("render progress read skipped: %s", exc)
        return None
    finally:
        if own_client and conn is not None:
            await _close_redis(conn)
    if not raw:
        return None
    total = _as_int(raw.get("total"))
    completed = _as_int(raw.get("completed"))
    percent = None
    if total > 0:
        percent = max(0, min(100, round(completed * 100 / total)))
    current_seq = _as_int(raw.get("current_seq"))
    return {
        "phase": raw.get("phase") or "rendering",
        "total": total,
        "completed": completed,
        "failed": _as_int(raw.get("failed")),
        "skipped": _as_int(raw.get("skipped")),
        "percent": percent,
        "current_seq": current_seq or None,
        "current_shot_id": raw.get("current_shot_id") or None,
        "current_text": raw.get("current_text") or "",
        "started_at": raw.get("started_at"),
        "updated_at": raw.get("updated_at"),
    }
