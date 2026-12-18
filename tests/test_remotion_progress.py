from __future__ import annotations

from app.agents.remotion.progress import (
    get_codegen_progress,
    increment_codegen_progress,
    set_codegen_phase,
    start_codegen_progress,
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


async def test_codegen_progress_tracks_counts_and_phase():
    fake = FakeRedis()
    await start_codegen_progress("ep-1", 3, client=fake)
    initial = await get_codegen_progress("ep-1", client=fake)
    assert initial is not None
    assert initial["phase"] == "generating"
    assert initial["total"] == 3
    assert initial["completed"] == 0
    assert initial["percent"] == 0

    await increment_codegen_progress("ep-1", skipped=True, client=fake)
    await increment_codegen_progress("ep-1", client=fake)
    await increment_codegen_progress("ep-1", failed=True, client=fake)
    await set_codegen_phase("ep-1", "validating", client=fake)

    progress = await get_codegen_progress("ep-1", client=fake)
    assert progress is not None
    assert progress["phase"] == "validating"
    assert progress["completed"] == 3
    assert progress["skipped"] == 1
    assert progress["failed"] == 1
    assert progress["percent"] == 100


async def test_codegen_progress_degrades_without_redis(monkeypatch):
    def broken():
        raise RuntimeError("redis down")

    monkeypatch.setattr("app.agents.remotion.progress._new_redis", broken)
    await start_codegen_progress("ep-2", 2)
    await increment_codegen_progress("ep-2")
    await set_codegen_phase("ep-2", "validating")
    assert await get_codegen_progress("ep-2") is None
