from __future__ import annotations

import asyncio
import io
import json
import re
from pathlib import Path

import pytest
from PIL import Image
from sqlalchemy import select

from app.agents.remotion.service import (
    generate_remotion_code,
    start_remotion_codegen,
)
from app.agents.remotion.web_images import (
    attach_web_images,
    normalize_web_image,
    search_web_images_for_shot,
    _ensure_public_url,
)
from app.core.config import get_settings
from app.models.core import (
    Asset,
    AssetStatus,
    AssetType,
    Episode,
    EpisodeStatus,
    RemotionShot,
    ScriptLine,
    Shot,
)
from app.providers.llm import DeepSeekClient


def _png_bytes(width: int = 800, height: int = 450, color=(210, 120, 60)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="PNG")
    return buffer.getvalue()


def test_normalize_web_image_resizes_and_rejects_tiny():
    data, suffix, width, height = normalize_web_image(_png_bytes(2000, 600))
    assert suffix == ".jpg"
    assert width == 1600
    assert height == 480
    with pytest.raises(ValueError):
        normalize_web_image(_png_bytes(100, 100))

    buffer = io.BytesIO()
    Image.new("RGBA", (900, 300), (10, 20, 30, 128)).save(buffer, format="PNG")
    _, suffix, width, height = normalize_web_image(buffer.getvalue())
    assert suffix == ".png"
    assert (width, height) == (900, 300)


def test_ensure_public_url_rejects_local_and_private_hosts():
    for url in (
        "http://127.0.0.1/x.png",
        "http://localhost/x.png",
        "http://10.0.0.8/x.png",
        "file:///etc/passwd",
    ):
        with pytest.raises(ValueError):
            asyncio.run(_ensure_public_url(url))


def test_deepseek_web_search_request_uses_server_tool_without_json_format(monkeypatch):
    captured: dict = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"needed": False, "queries": [], "images": []}
                            )
                        },
                    }
                ],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 5,
                    "server_tool_use": {"tool_search": 0, "tool_image_search": 0},
                },
            }

    class FakeClient:
        def __init__(self, **kwargs):
            captured["timeout"] = kwargs.get("timeout")

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, headers=None, json=None):
            captured["url"] = url
            captured["payload"] = json
            return FakeResponse()

    monkeypatch.setattr(
        "app.providers.llm.httpx.AsyncClient", lambda **kwargs: FakeClient(**kwargs)
    )
    client = DeepSeekClient(
        api_key="test-key",
        base_url="https://api.deepseek.com",
        model="deepseek-flash",
    )
    result = asyncio.run(client.chat_web_search_json("system", "user"))
    assert result == {"needed": False, "queries": [], "images": []}
    assert captured["url"] == "https://api.deepseek.com/chat/completions"
    payload = captured["payload"]
    assert payload["tools"] == [{"type": "deepseek_web_search"}]
    assert "response_format" not in payload
    assert payload["stream"] is False


async def test_search_web_images_returns_empty_when_agent_says_not_needed(tmp_path):
    class NoNeedLLM:
        async def chat_web_search_json(
            self, system, user, *, max_tokens=4096, timeout_s=None
        ):
            return {"needed": False, "queries": [], "images": []}

    entries = await search_web_images_for_shot(
        NoNeedLLM(),
        context={"title": "复利", "topic": "复利", "summary": ""},
        payload={
            "section": "问题",
            "narration": "每天进步一点点，一年后变化很大。",
            "card": None,
            "style": {"name": "Claude 暖纸"},
        },
        workdir=tmp_path,
        max_images=2,
        timeout_s=10,
    )
    assert entries == []


async def test_search_web_images_skips_broken_downloads(tmp_path):
    class BrokenFirstLLM:
        async def chat_web_search_json(
            self, system, user, *, max_tokens=4096, timeout_s=None
        ):
            return {
                "needed": True,
                "queries": ["prism"],
                "images": [
                    {
                        "image_url": "https://example.com/broken.jpg",
                        "source_url": "https://example.com/broken",
                        "title": "坏链接",
                    },
                    {
                        "image_url": "https://example.com/good.jpg",
                        "source_url": "https://example.com/good",
                        "title": "好图片",
                    },
                ],
            }

    async def fake_fetch(url: str, *, timeout_s: float = 30.0) -> bytes:
        if "broken" in url:
            raise ValueError("download failed")
        return _png_bytes(900, 500)

    monkeypatch_settings = get_settings()
    old_root = monkeypatch_settings.asset_root
    monkeypatch_settings.asset_root = str(tmp_path / "assets")
    try:
        # 需要在项目根内计算相对路径，这里只测试下载/规范化环节。
        from app.storage import paths as storage_paths

        original_project_root = storage_paths.PROJECT_ROOT
        storage_paths.PROJECT_ROOT = tmp_path
        try:
            entries = await search_web_images_for_shot(
                BrokenFirstLLM(),
                context={"title": "测试", "topic": "测试", "summary": ""},
                payload={"section": "问题", "narration": "测试", "style": {}},
                workdir=tmp_path / "workdir",
                max_images=2,
                timeout_s=10,
                fetch_image=fake_fetch,
            )
        finally:
            storage_paths.PROJECT_ROOT = original_project_root
    finally:
        monkeypatch_settings.asset_root = old_root
    assert len(entries) == 1
    assert entries[0]["image_url"] == "https://example.com/good.jpg"
    assert (tmp_path / "workdir" / "public" / "assets" / Path(entries[0]["static_file"]).name).is_file()


def test_attach_web_images_replace_drops_old_web_assets():
    payload = {
        "assets": [
            {"static_file": "assets/base.png", "checksum": "a"},
            {
                "static_file": "assets/old.png",
                "checksum": "b",
                "kind": "web_image",
            },
        ],
        "web_images": [{"static_file": "assets/old.png"}],
    }
    entry = {
        "static_file": "assets/new.png",
        "path": "data/assets/web_image/new.png",
        "checksum": "c",
        "image_url": "https://example.com/new.png",
        "source_url": "https://example.com",
        "title": "新图",
        "site": "Example",
        "license": "CC BY 4.0",
        "description": "新图片",
    }
    attach_web_images(payload, [entry], replace=True)
    assert [item["static_file"] for item in payload["assets"]] == [
        "assets/base.png",
        "assets/new.png",
    ]
    assert payload["web_images"][0]["static_file"] == "assets/new.png"


async def seed_ready_episode(session, episode_id: str) -> None:
    session.add(
        ScriptLine(
            episode_id=episode_id,
            seq=1,
            speaker="narrator",
            section="问题",
            text="牛顿让太阳光穿过三棱镜分解成七色光",
            char_count=18,
        )
    )
    await session.flush()
    line = await session.scalar(
        select(ScriptLine).where(ScriptLine.episode_id == episode_id)
    )
    session.add(
        Shot(
            episode_id=episode_id,
            script_line_id=line.id,
            seq=1,
            duration_ms=2000,
            card_type="pure_text",
            card_payload={"text": "三棱镜色散"},
            character_image="character_packs/placeholder/character.png",
            character_position="left",
            bg="paper",
        )
    )
    episode = await session.get(Episode, episode_id)
    episode.status = EpisodeStatus.READY
    await session.commit()


class WebSearchRemotionLLM:
    def __init__(self) -> None:
        self.search_calls = 0
        self.code_calls = 0
        self.search_prompts: list[str] = []
        self.code_prompts: list[str] = []

    async def chat_web_search_json(
        self, system, user, *, max_tokens=4096, timeout_s=None
    ):
        self.search_calls += 1
        self.search_prompts.append(user)
        return {
            "needed": True,
            "queries": ["prism light dispersion"],
            "images": [
                {
                    "image_url": "https://example.com/prism.jpg",
                    "source_url": "https://example.com/prism",
                    "title": "三棱镜色散",
                    "site": "Example",
                    "license": "CC BY-SA 4.0",
                    "description": "白光穿过三棱镜的照片",
                }
            ],
        }

    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        self.code_calls += 1
        self.code_prompts.append(user)
        match = re.search(r"assets/[0-9a-f]{16}\.(?:png|jpg)", user)
        assert match, user
        static_file = match.group(0)
        code = (
            "import {Img, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';\n"
            "import {Stage} from '../components/Stage';\n"
            "import {Character} from '../components/Character';\n"
            "import {SafeContent, Headline} from '../components/typography';\n"
            "import {useEpisodeStyle} from '../components/StyleTheme';\n"
            "export const Shot_0001 = () => {\n"
            "  const frame = useCurrentFrame();\n"
            "  const {fps} = useVideoConfig();\n"
            "  const t = useEpisodeStyle().tokens;\n"
            "  const enter = spring({frame, fps, config: {damping: 14, stiffness: 110}});\n"
            "  return (\n"
            "    <Stage>\n"
            '      <Character src="assets/character.png" side="left" '
            "offsetX={(1 - enter) * -440} opacity={enter} "
            "scale={0.94 + enter * 0.06} rotate={(1 - enter) * -2} />\n"
            '      <SafeContent characterSide="left">\n'
            f'        <Img src={{staticFile("{static_file}")}} '
            "style={{position: 'absolute', left: 0, top: 0, width: 760, "
            "height: 500, objectFit: 'cover', borderRadius: 18, "
            "border: `3px solid ${t.line}`}} />\n"
            '        <Headline size="lead" style={{position: \'absolute\', left: 0, '
            "top: 540, width: 760, opacity: enter, "
            "transform: `translateY(${(1 - enter) * -120}px)`}}>\n"
            '          牛顿让太阳光穿过三棱镜\n'
            "        </Headline>\n"
            "      </SafeContent>\n"
            "    </Stage>\n"
            "  );\n"
            "};\n"
        )
        return {
            "schema_version": "1",
            "component_name": "Shot_0001",
            "code": code,
            "summary": "带网络图片的镜头",
        }


async def test_codegen_searches_downloads_persists_and_reuses_web_images(
    episode, session, tmp_path, monkeypatch
):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    monkeypatch.setattr(settings, "asset_root", str(tmp_path / "assets"))
    monkeypatch.setattr(settings, "remotion_work_root", str(tmp_path / "remotion"))
    monkeypatch.setattr(settings, "remotion_web_search_enabled", True)
    monkeypatch.setattr(settings, "remotion_web_search_max_images", 2)
    monkeypatch.setattr("app.storage.paths.PROJECT_ROOT", tmp_path)

    fetched: list[str] = []

    async def fake_fetch(url: str, *, timeout_s: float = 30.0) -> bytes:
        fetched.append(url)
        return _png_bytes(900, 500)

    monkeypatch.setattr(
        "app.agents.remotion.web_images.fetch_web_image", fake_fetch
    )
    llm = WebSearchRemotionLLM()
    monkeypatch.setattr("app.agents.remotion.service.build_llm", lambda: llm)
    monkeypatch.setattr(
        "app.agents.remotion.docker.validate_workdir", lambda workdir: ""
    )
    monkeypatch.setattr(
        "app.agents.remotion.docker.image_digest", lambda: "sha256:test"
    )

    _, node = await start_remotion_codegen(session, ep["id"])
    await session.commit()
    result = await generate_remotion_code(session, ep["id"], node.id)
    await session.commit()

    assert result["failures"] == {}, result["failures"]
    assert llm.search_calls == 1
    assert llm.code_calls == 1
    assert fetched == ["https://example.com/prism.jpg"]
    assert "牛顿让太阳光穿过三棱镜" in llm.search_prompts[0]
    assert '"kind": "web_image"' in llm.code_prompts[0]

    meta = result["meta"]
    assert meta["enabled"] is True
    workdir = Path(meta["work_dir"])
    if not workdir.is_absolute():
        workdir = Path.cwd() / workdir
    static_files = list((workdir / "public" / "assets").glob("*.jpg"))
    assert static_files, "web image was not copied into workdir public/assets"
    index = json.loads((workdir / "web_images.json").read_text(encoding="utf-8"))
    assert len(index) == 1
    entry = next(iter(index.values()))[0]
    assert entry["static_file"] == f"assets/{static_files[0].name}"
    assert entry["source_url"] == "https://example.com/prism"
    assert (tmp_path / "assets" / "web_image" / static_files[0].name).is_file()

    assets = list(await session.scalars(select(Asset)))
    assert len(assets) == 1
    asset = assets[0]
    assert asset.type == AssetType.WEB_IMAGE
    assert asset.source == "web_search"
    assert asset.status == AssetStatus.CANDIDATE
    assert asset.reference == "https://example.com/prism"
    assert asset.meta["image_url"] == "https://example.com/prism.jpg"
    assert asset.meta["license"] == "CC BY-SA 4.0"
    assert asset.provider == "deepseek_web_search"

    row = await session.scalar(
        select(RemotionShot).where(RemotionShot.episode_id == ep["id"])
    )
    assert row is not None and row.status == "READY"

    # 第二次运行命中镜头缓存：不再调用联网搜索或代码生成，但网络图片文件仍会被恢复。
    from app.models.core import NodeStatus

    node.status = NodeStatus.SUCCESS
    await session.commit()
    _, node2 = await start_remotion_codegen(session, ep["id"])
    await session.commit()
    result2 = await generate_remotion_code(session, ep["id"], node2.id)
    await session.commit()
    assert result2["failures"] == {}, result2["failures"]
    assert llm.search_calls == 1
    assert llm.code_calls == 1
    assert (workdir / "public" / "assets" / static_files[0].name).is_file()
