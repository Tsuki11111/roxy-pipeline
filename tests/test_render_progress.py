from __future__ import annotations

from app.core.config import get_settings
from app.models.core import Episode, EpisodeStatus
from app.render.progress import (
    get_render_progress,
    increment_render_progress,
    set_render_current,
    set_render_phase,
    start_render_progress,
)


class FakeRedis:
    def __init__(self):
        self.hashes: dict[str, dict[str, str]] = {}

    async def delete(self, key: str) -> int:
        self.hashes.pop(key, None)
        return 1

    async def hset(
        self,
        key: str,
        field: str | None = None,
        value: str | None = None,
        mapping: dict[str, str] | None = None,
    ) -> int:
        bucket = self.hashes.setdefault(key, {})
        if mapping:
            bucket.update(mapping)
        elif field is not None and value is not None:
            bucket[field] = value
        return 1

    async def hincrby(self, key: str, field: str, amount: int = 1) -> int:
        bucket = self.hashes.setdefault(key, {})
        result = int(bucket.get(field, "0")) + amount
        bucket[field] = str(result)
        return result

    async def expire(self, key: str, ttl: int) -> bool:
        return True

    async def hgetall(self, key: str) -> dict[str, str]:
        return dict(self.hashes.get(key, {}))


async def test_render_progress_tracks_shots_and_phase():
    fake = FakeRedis()
    await start_render_progress("ep-1", 3, client=fake)
    initial = await get_render_progress("ep-1", client=fake)
    assert initial is not None
    assert initial["phase"] == "rendering"
    assert initial["total"] == 3
    assert initial["completed"] == 0
    assert initial["current_seq"] is None

    await set_render_current("ep-1", 2, "shot-2", "第二镜台词", client=fake)
    await increment_render_progress("ep-1", skipped=True, client=fake)
    await increment_render_progress("ep-1", client=fake)
    await increment_render_progress("ep-1", failed=True, client=fake)
    await set_render_phase("ep-1", "concatenating", client=fake)

    progress = await get_render_progress("ep-1", client=fake)
    assert progress is not None
    assert progress["phase"] == "concatenating"
    assert progress["completed"] == 3
    assert progress["skipped"] == 1
    assert progress["failed"] == 1
    assert progress["percent"] == 100
    assert progress["current_seq"] == 2
    assert progress["current_shot_id"] == "shot-2"
    assert progress["current_text"] == "第二镜台词"


async def test_render_progress_degrades_without_redis(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "render_progress_enabled", True)

    def broken():
        raise RuntimeError("redis down")

    monkeypatch.setattr("app.render.progress._new_redis", broken)
    await start_render_progress("ep-2", 2)
    await set_render_current("ep-2", 1, "shot-1")
    await increment_render_progress("ep-2")
    await set_render_phase("ep-2", "concatenating")
    assert await get_render_progress("ep-2") is None


async def test_get_episode_includes_live_render_progress(
    client, episode, session, monkeypatch
):
    _, ep = episode
    row = await session.get(Episode, ep["id"])
    assert row is not None
    row.status = EpisodeStatus.RENDERING
    row.current_node = "render.episode"
    await session.commit()

    async def fake_progress(episode_id: str):
        assert episode_id == ep["id"]
        return {
            "phase": "rendering",
            "total": 42,
            "completed": 5,
            "failed": 0,
            "skipped": 1,
            "percent": 12,
            "current_seq": 7,
            "current_shot_id": "shot-7",
            "current_text": "正在讲解第七镜",
        }

    monkeypatch.setattr(
        "app.api.routes.episodes.crud.get_render_progress", fake_progress
    )
    response = await client.get(f"/api/v1/episodes/{ep['id']}")
    assert response.status_code == 200, response.text
    progress = response.json()["render_progress"]
    assert progress["completed"] == 5
    assert progress["total"] == 42
    assert progress["current_seq"] == 7
    assert progress["current_text"] == "正在讲解第七镜"
