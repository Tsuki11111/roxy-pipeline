from __future__ import annotations


async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


async def test_create_series_and_episode(client):
    episode_response = await client.post(
        "/api/v1/episodes",
        json={"title": "第一集", "topic": "测试"},
    )
    assert episode_response.status_code == 201, episode_response.text
    episode = episode_response.json()
    assert episode["status"] == "DRAFT"
    assert episode["series_id"] is None

    series_response = await client.post(
        "/api/v1/series",
        json={
            "name": "AI 科普测试系列",
            "section_labels": ["问题", "概念", "解决"],
            "character_pack_id": "roxy",
            "watermark": "test",
            "episode_ids": [episode["id"]],
        },
    )
    assert series_response.status_code == 201, series_response.text
    series = series_response.json()
    assert series["name"] == "AI 科普测试系列"
    assert series["episode_count"] == 1

    get_response = await client.get(f"/api/v1/episodes/{episode['id']}")
    assert get_response.status_code == 200
    body = get_response.json()
    assert body["title"] == "第一集"
    assert body["series_id"] == series["id"]

    list_response = await client.get("/api/v1/episodes", params={"status": "DRAFT"})
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1


async def test_episode_requires_existing_series(client):
    response = await client.post(
        "/api/v1/episodes",
        json={"series_id": "missing", "title": "x"},
    )
    assert response.status_code == 404


async def test_create_series_requires_at_least_one_episode(client):
    base = {
        "name": "空系列",
        "section_labels": ["问题", "解决", "结尾"],
    }
    missing = await client.post("/api/v1/series", json=base)
    assert missing.status_code == 422
    empty = await client.post("/api/v1/series", json={**base, "episode_ids": []})
    assert empty.status_code == 422

    bad_episode = await client.post(
        "/api/v1/series", json={**base, "episode_ids": ["missing"]}
    )
    assert bad_episode.status_code == 404


async def test_assign_move_and_remove_episode_series(client):
    ep1 = (
        await client.post("/api/v1/episodes", json={"title": "视频 1"})
    ).json()
    ep2 = (
        await client.post("/api/v1/episodes", json={"title": "视频 2"})
    ).json()
    series = (
        await client.post(
            "/api/v1/series",
            json={
                "name": "系列 A",
                "section_labels": ["问题", "解决", "结尾"],
                "episode_ids": [ep1["id"]],
            },
        )
    ).json()

    assigned = await client.patch(
        f"/api/v1/episodes/{ep2['id']}",
        json={"series_id": series["id"]},
    )
    assert assigned.status_code == 200
    assert assigned.json()["series_id"] == series["id"]
    listed = (await client.get("/api/v1/series")).json()
    assert listed[0]["episode_count"] == 2

    removed_one = await client.patch(
        f"/api/v1/episodes/{ep1['id']}",
        json={"series_id": None},
    )
    assert removed_one.status_code == 200
    assert removed_one.json()["series_id"] is None
    still_there = await client.get(f"/api/v1/series/{series['id']}")
    assert still_there.status_code == 200
    assert still_there.json()["episode_count"] == 1

    removed_last = await client.patch(
        f"/api/v1/episodes/{ep2['id']}",
        json={"series_id": None},
    )
    assert removed_last.status_code == 200
    assert removed_last.json()["series_id"] is None
    gone = await client.get(f"/api/v1/series/{series['id']}")
    assert gone.status_code == 404

    missing = await client.patch(
        f"/api/v1/episodes/{ep2['id']}", json={"series_id": "missing"}
    )
    assert missing.status_code == 404


async def test_create_series_moving_episode_cleans_old_empty_series(client):
    ep = (
        await client.post("/api/v1/episodes", json={"title": "迁移视频"})
    ).json()
    old_series = (
        await client.post(
            "/api/v1/series",
            json={
                "name": "旧系列",
                "section_labels": ["问题", "解决", "结尾"],
                "episode_ids": [ep["id"]],
            },
        )
    ).json()
    new_series = await client.post(
        "/api/v1/series",
        json={
            "name": "新系列",
            "section_labels": ["问题", "解决", "结尾"],
            "episode_ids": [ep["id"]],
        },
    )
    assert new_series.status_code == 201
    assert new_series.json()["episode_count"] == 1
    assert (await client.get(f"/api/v1/series/{old_series['id']}")).status_code == 404
    episode = (await client.get(f"/api/v1/episodes/{ep['id']}")).json()
    assert episode["series_id"] == new_series.json()["id"]


async def test_delete_series_keeps_videos(client):
    ep = (
        await client.post("/api/v1/episodes", json={"title": "保留视频"})
    ).json()
    series = (
        await client.post(
            "/api/v1/series",
            json={
                "name": "待删除系列",
                "section_labels": ["问题", "解决", "结尾"],
                "episode_ids": [ep["id"]],
            },
        )
    ).json()
    response = await client.delete(f"/api/v1/series/{series['id']}")
    assert response.status_code == 204
    assert (await client.get(f"/api/v1/series/{series['id']}")).status_code == 404
    episode = await client.get(f"/api/v1/episodes/{ep['id']}")
    assert episode.status_code == 200
    assert episode.json()["series_id"] is None


async def test_delete_episode_cleans_empty_series(client):
    ep1 = (
        await client.post("/api/v1/episodes", json={"title": "视频 A"})
    ).json()
    ep2 = (
        await client.post("/api/v1/episodes", json={"title": "视频 B"})
    ).json()
    series = (
        await client.post(
            "/api/v1/series",
            json={
                "name": "待清理系列",
                "section_labels": ["问题", "解决", "结尾"],
                "episode_ids": [ep1["id"], ep2["id"]],
            },
        )
    ).json()

    first_delete = await client.delete(f"/api/v1/episodes/{ep1['id']}")
    assert first_delete.status_code == 204
    remaining = await client.get(f"/api/v1/series/{series['id']}")
    assert remaining.status_code == 200
    assert remaining.json()["episode_count"] == 1

    last_delete = await client.delete(f"/api/v1/episodes/{ep2['id']}")
    assert last_delete.status_code == 204
    assert (await client.get(f"/api/v1/series/{series['id']}")).status_code == 404


async def test_standalone_episode_script_and_storyboard_use_defaults(client):
    episode = (
        await client.post("/api/v1/episodes", json={"title": "独立视频"})
    ).json()
    script = await client.get(f"/api/v1/episodes/{episode['id']}/script")
    assert script.status_code == 200
    assert script.json()["lines"] == []

    storyboard = await client.get(f"/api/v1/episodes/{episode['id']}/storyboard")
    assert storyboard.status_code == 200
    rhythm = storyboard.json()["rhythm"]
    assert "缺少章节分镜：问题" in rhythm["errors"]
    assert "缺少章节分镜：结尾" in rhythm["errors"]
