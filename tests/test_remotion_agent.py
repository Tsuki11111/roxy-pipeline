from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import select

from app.agents.remotion.service import (
    RemotionPolicyError,
    _check_continuity,
    _check_layering,
    _check_layout,
    _generate_one,
    _prepare_workdir,
    generate_remotion_code,
    start_remotion_codegen,
)
from app.providers.llm import (
    LLMTruncatedError,
    current_thinking_override,
)
from app.render.service import RenderRequestError, start_auto_render
from app.core.config import get_settings
from app.models.core import (
    Episode,
    EpisodeStatus,
    NodeRun,
    OutboxEvent,
    RemotionShot,
    ScriptLine,
    Shot,
)

CODE = """import {spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Stage} from '../components/Stage';
import {Character} from '../components/Character';
import {SafeContent, Headline} from '../components/typography';
import {useEpisodeStyle} from '../components/StyleTheme';

export const Shot_0001 = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const enter = spring({frame, fps, config: {damping: 14, stiffness: 110}});
  return (
    <Stage>
      <Character
        src="assets/character.png"
        side="left"
        offsetX={(1 - enter) * 320}
        opacity={enter}
        scale={0.94 + enter * 0.06}
      />
      <SafeContent characterSide="left">
        <Headline style={{position: 'absolute', left: 0, top: 0, color: t.ink}}>
          测试镜头
        </Headline>
      </SafeContent>
    </Stage>
  );
};
"""


class FakeRemotionLLM:
    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        return {
            "schema_version": "1",
            "component_name": "Shot_0001",
            "code": CODE,
            "summary": "test shot",
        }


class ThinkingCaptureRemotionLLM(FakeRemotionLLM):
    def __init__(self, *, fail_first: bool = False) -> None:
        self.provider = "deepseek"
        self.fail_first = fail_first
        self.calls: list[tuple[tuple[bool, str | None] | None, int]] = []

    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        self.calls.append((current_thinking_override(), max_tokens))
        if self.fail_first and len(self.calls) == 1:
            raise LLMTruncatedError("response truncated by max_tokens")
        return await super().chat_json(
            system, user, temperature=temperature, max_tokens=max_tokens
        )


class CapturingRemotionLLM(FakeRemotionLLM):
    def __init__(self) -> None:
        self.user = ""

    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        self.user = user
        return await super().chat_json(
            system, user, temperature=temperature, max_tokens=max_tokens
        )


class TruncateOnceRemotionLLM(FakeRemotionLLM):
    def __init__(self) -> None:
        self.users: list[str] = []

    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        self.users.append(user)
        if len(self.users) == 1:
            raise LLMTruncatedError("response truncated by max_tokens")
        return await super().chat_json(
            system, user, temperature=temperature, max_tokens=max_tokens
        )


class LayoutRetryRemotionLLM(FakeRemotionLLM):
    def __init__(self) -> None:
        self.users: list[str] = []

    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        self.users.append(user)
        if len(self.users) == 1:
            return {
                "schema_version": "1",
                "component_name": "Shot_0001",
                "code": CODE.replace(
                    "</Stage>",
                    "      <Diagram x={0} top={100} />\n    </Stage>",
                ),
                "summary": "bad layout",
            }
        return await super().chat_json(
            system, user, temperature=temperature, max_tokens=max_tokens
        )


class CardRemotionLLM:
    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        return {
            "schema_version": "1",
            "component_name": "Shot_0001",
            "code": (
                "import {Card} from '../components/Card';\n"
                "export const Shot_0001 = () => <Card kind=\"icon\" lines={['x']} />;\n"
            ),
            "summary": "uses legacy card",
        }


class LabelRemotionLLM:
    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        return {
            "schema_version": "1",
            "component_name": "Shot_0001",
            "code": (
                "import {Label} from '../components/Label';\n"
                "export const Shot_0001 = () => <Label left={10} top={10} text=\"蓝光\" />;\n"
            ),
            "summary": "uses keyword label",
        }


class CaptionRemotionLLM:
    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        return {
            "schema_version": "1",
            "component_name": "Shot_0001",
            "code": (
                "import {Caption} from '../components/Caption';\n"
                "export const Shot_0001 = () => <Caption lines={['蓝光']} />;\n"
            ),
            "summary": "uses caption",
        }


class BoardRemotionLLM:
    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        return {
            "schema_version": "1",
            "component_name": "Shot_0001",
            "code": (
                "import {Board} from '../components/Board';\n"
                "export const Shot_0001 = () => <Board text=\"蓝光\" />;\n"
            ),
            "summary": "uses board",
        }


class PaperCardLLM:
    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        return {
            "schema_version": "1",
            "component_name": "Shot_0001",
            "code": (
                "import {PaperCard} from '../components/PaperCard';\n"
                "export const Shot_0001 = () => "
                "<PaperCard variant=\"note\" tone=\"cream\" text=\"蓝光\" />;\n"
            ),
            "summary": "uses removed paper card",
        }


def test_check_layering_rejects_character_above_content():
    with pytest.raises(RemotionPolicyError):
        _check_layering('<Character src="x" zIndex={20} />')
    with pytest.raises(RemotionPolicyError):
        _check_layering('<Character src="x" style={{zIndex: 9}} />')
    _check_layering('<Character src="x" zIndex={3} />')


def test_check_layout_forbids_character_content_overlap():
    left = {"character": {"position": "left"}}
    with pytest.raises(RemotionPolicyError):
        _check_layout('<InfoPanel left={600} width={790} />', left)
    _check_layout('<InfoPanel left={900} width={790} />', left)
    with pytest.raises(RemotionPolicyError):
        _check_layout('<DimPanel x={560} />', left)

    right = {"character": {"position": "right"}}
    with pytest.raises(RemotionPolicyError):
        _check_layout('<InfoPanel left={600} width={790} />', right)
    _check_layout('<InfoPanel left={200} width={790} />', right)

    center = {"character": {"position": "center"}}
    with pytest.raises(RemotionPolicyError):
        _check_layout('<InfoPanel left={800} width={600} />', center)
    _check_layout('<InfoPanel left={200} width={300} />', center)

    svg_scene = (
        '<svg style={{position: "absolute", left: 920}}>'
        '<g transform="translate(920, 100)">'
        '<IsoBox x={0} y={0} w={8} d={8} h={0.7} />'
        "</g></svg>"
    )
    _check_layout(svg_scene, left)


def test_check_continuity_accepts_dynamic_entity_marker():
    payload = {
        "continuity": {
            "scene": {
                "entities": [
                    {"id": "short", "name": "短期记忆"},
                    {"id": "long", "name": "长期记忆"},
                ]
            }
        }
    }
    code = (
        'const Drawer = ({entity}) => <g data-entity={entity} />;\n'
        '<Drawer entity="short" />\n<Drawer entity="long" />'
    )
    assert _check_continuity(code, payload) is None
    missing = _check_continuity('<g data-entity="short" />', payload)
    assert missing and "long" in missing


def test_remotion_prompt_reuses_cached_prefix():
    from app.agents.remotion.prompts import (
        load_prompt,
        load_skill,
        load_style_guide,
        load_system_prompt,
    )

    system = load_system_prompt()
    style_guide = load_style_guide("claude-paper")
    values = {
        "title": "标题",
        "topic": "主题",
        "summary": "摘要",
        "outline": "[]",
        "shot_json": "{}",
        "assets_json": "[]",
        "previous_tail": "无",
        "error_feedback": "无",
        "component_name": "Shot_0001",
        "style_guide": style_guide,
        "visual_plan_json": '{"throughline": "测试主线", "motifs": []}',
        "shot_plan_json": '{"shot": {"seq": 1}}',
        "pattern_name": "隐喻场景",
        "pattern_recipe": "模式配方",
        "neighbors_json": "无",
    }
    first = load_prompt("generate_shot.md", **values)
    values["shot_json"] = '{"shot_id": "shot-2"}'
    second = load_prompt("generate_shot.md", **values)

    assert load_skill().strip() in system
    assert "Remotion Shot Skill" not in first
    assert load_skill().strip() not in first
    assert first.split("## 镜头")[0] == second.split("## 镜头")[0]
    assert style_guide in first.split("## 镜头")[0]
    assert "card_style" not in system
    assert "card_style" not in first
    assert "背景与文字" in style_guide
    assert "PaperCard" not in style_guide
    assert "FONT_FAMILY" in system
    assert "设计系统与排版组件" in first
    assert "line_timings" in first
    assert "typography" in system


def test_generate_one_rejects_caption():
    import asyncio

    payload = {
        "component_name": "Shot_0001",
        "assets": [],
        "previous_tail": "",
        "narration": "蓝光波长短，容易被散射到四面八方。",
        "card": {"text": "蓝光波长短"},
    }
    with pytest.raises(RemotionPolicyError):
        asyncio.run(
            _generate_one(
                CaptionRemotionLLM(),
                context={"title": "t", "topic": "t", "summary": "", "outline": "[]"},
                payload=payload,
            )
        )


class StaticCharacterLLM:
    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        return {
            "schema_version": "1",
            "component_name": "Shot_0001",
            "code": (
                "import {Character} from '../components/Character';\n"
                "export const Shot_0001 = () => "
                "<Character src=\"assets/x.png\" side=\"left\" height={1000} />;\n"
            ),
            "summary": "static character",
        }


def test_generate_one_rejects_static_character():
    import asyncio

    payload = {
        "component_name": "Shot_0001",
        "assets": [],
        "previous_tail": "",
        "character": {"static_file": "assets/x.png", "position": "left"},
    }
    with pytest.raises(RemotionPolicyError):
        asyncio.run(
            _generate_one(
                StaticCharacterLLM(),
                context={"title": "t", "topic": "t", "summary": "", "outline": "[]"},
                payload=payload,
            )
        )


def test_generate_one_rejects_paper_card():
    import asyncio

    payload = {
        "component_name": "Shot_0001",
        "assets": [],
        "previous_tail": "",
        "narration": "蓝光波长短，容易被散射到四面八方。",
        "card": {"text": "蓝光波长短"},
    }
    with pytest.raises(RemotionPolicyError):
        asyncio.run(
            _generate_one(
                PaperCardLLM(),
                context={"title": "t", "topic": "t", "summary": "", "outline": "[]"},
                payload=payload,
            )
        )


def test_generate_one_rejects_board():
    import asyncio

    payload = {
        "component_name": "Shot_0001",
        "assets": [],
        "previous_tail": "",
        "narration": "蓝光波长短，容易被散射到四面八方。",
        "card": {"text": "蓝光波长短"},
    }
    with pytest.raises(RemotionPolicyError):
        asyncio.run(
            _generate_one(
                BoardRemotionLLM(),
                context={"title": "t", "topic": "t", "summary": "", "outline": "[]"},
                payload=payload,
            )
        )


def test_generate_one_rejects_label():
    import asyncio

    payload = {
        "component_name": "Shot_0001",
        "assets": [],
        "previous_tail": "",
        "narration": "蓝光波长短，容易被散射到四面八方。",
        "card": {"text": "蓝光波长短"},
    }
    with pytest.raises(RemotionPolicyError):
        asyncio.run(
            _generate_one(
                LabelRemotionLLM(),
                context={"title": "t", "topic": "t", "summary": "", "outline": "[]"},
                payload=payload,
            )
        )


def test_generate_one_rejects_legacy_card():
    import asyncio

    payload = {
        "component_name": "Shot_0001",
        "assets": [],
        "previous_tail": "",
    }
    with pytest.raises(RemotionPolicyError):
        asyncio.run(
            _generate_one(
                CardRemotionLLM(),
                context={"title": "t", "topic": "t", "summary": "", "outline": "[]"},
                payload=payload,
            )
        )


async def seed_ready_episode(session, episode_id: str) -> None:
    session.add(
        ScriptLine(
            episode_id=episode_id,
            seq=1,
            speaker="narrator",
            section="问题",
            text="这是用于 Remotion 测试的一句台词",
            char_count=15,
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
            card_payload={"text": "测试卡片"},
            character_image="character_packs/placeholder/character.png",
            character_position="left",
            bg="paper",
        )
    )
    episode = await session.get(Episode, episode_id)
    episode.status = EpisodeStatus.READY
    await session.commit()


async def test_cancel_remotion_codegen(client, episode, session):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    start = await client.post(
        f"/api/v1/episodes/{ep['id']}/actions/generate-remotion", json={}
    )
    assert start.status_code == 202, start.text
    node_id = start.json()["operation_id"]

    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/actions/cancel-remotion"
    )
    assert response.status_code == 202, response.text
    node = await session.get(NodeRun, node_id)
    await session.refresh(node)
    assert node.status == "INTERRUPTED"
    episode_row = await session.get(Episode, ep["id"])
    await session.refresh(episode_row)
    assert episode_row.current_node is None
    assert episode_row.remotion_meta["status"] == "cancelled"
    assert episode_row.health == "WARNING"

    restart = await client.post(
        f"/api/v1/episodes/{ep['id']}/actions/generate-remotion", json={}
    )
    assert restart.status_code == 202, restart.text
    await session.refresh(episode_row)
    assert episode_row.remotion_meta["status"] == "generating"
    assert "cancel_requested" not in episode_row.remotion_meta


async def test_start_auto_render_queues_codegen(episode, session):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    episode_row = await session.get(Episode, ep["id"])
    episode_row.status = EpisodeStatus.ALIGNING
    await session.commit()

    _, node = await start_auto_render(session, ep["id"])
    await session.commit()

    assert node.node_key == "remotion.codegen"
    event = await session.scalar(
        select(OutboxEvent).where(OutboxEvent.event_type == "remotion.generate")
    )
    assert event is not None
    assert event.payload["auto_render"] is True


async def test_auto_render_requires_remotion_in_only_mode(
    episode, session, monkeypatch
):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_only", True)
    monkeypatch.setattr(settings, "remotion_auto_codegen", False)

    with pytest.raises(RenderRequestError):
        await start_auto_render(session, ep["id"])


async def test_generate_one_revision_includes_current_code_and_instruction():
    llm = CapturingRemotionLLM()
    payload = {
        "shot_id": "shot-1",
        "component_name": "Shot_0001",
        "assets": [],
        "previous_tail": "",
    }
    result = await _generate_one(
        llm,
        context={
            "title": "测试",
            "topic": "测试",
            "summary": "",
            "outline": "[]",
        },
        payload=payload,
        instruction="把右上角的星星移出文字区域",
        current_code=CODE,
    )
    assert result.code == CODE.strip()
    assert "把右上角的星星移出文字区域" in llm.user
    assert "当前 TSX" in llm.user
    assert "Shot_0001" in llm.user


async def test_start_remotion_codegen_queues_task(client, episode, session):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])

    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/actions/generate-remotion",
        json={},
    )
    assert response.status_code == 202, response.text
    body = response.json()
    assert body["node_key"] == "remotion.codegen"
    assert body["status"] == "READY"

    node = await session.get(NodeRun, body["operation_id"])
    assert node is not None
    assert node.status == "PENDING"
    event = await session.scalar(
        select(OutboxEvent).where(OutboxEvent.event_type == "remotion.generate")
    )
    assert event is not None
    assert event.payload["episode_id"] == ep["id"]


async def test_get_remotion_includes_live_progress(client, episode, session, monkeypatch):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    start = await client.post(
        f"/api/v1/episodes/{ep['id']}/actions/generate-remotion", json={}
    )
    assert start.status_code == 202, start.text

    async def fake_progress(episode_id: str):
        assert episode_id == ep["id"]
        return {
            "phase": "generating",
            "total": 1,
            "completed": 0,
            "failed": 0,
            "skipped": 0,
            "percent": 0,
        }

    monkeypatch.setattr(
        "app.api.routes.episodes.render.get_codegen_progress", fake_progress
    )
    response = await client.get(f"/api/v1/episodes/{ep['id']}/remotion")
    assert response.status_code == 200, response.text
    progress = response.json()["meta"]["progress"]
    assert progress["phase"] == "generating"
    assert progress["total"] == 1


async def test_revise_remotion_shot_queues_instruction(client, episode, session):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    shot = await session.scalar(select(Shot).where(Shot.episode_id == ep["id"]))
    session.add(
        RemotionShot(
            episode_id=ep["id"],
            shot_id=shot.id,
            composition_id="Shot-0001",
            code_hash="abc",
            code_path="src/shots/shot_0001.tsx",
            input_hash="input",
            status="READY",
            attempts=1,
            prompt_hash="prompt",
            model="test",
            image_digest="sha256:test",
        )
    )
    await session.commit()

    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/remotion/shots/{shot.id}/revise",
        json={"instruction": "把右上角的星星移出卡片，其他不变"},
    )
    assert response.status_code == 202, response.text
    body = response.json()
    assert body["node_key"] == "remotion.codegen"

    event = await session.scalar(
        select(OutboxEvent).where(OutboxEvent.event_type == "remotion.generate")
    )
    assert event is not None
    assert event.payload["shot_ids"] == [shot.id]
    assert event.payload["auto_render"] is True
    assert event.payload["instructions"] == {
        shot.id: "把右上角的星星移出卡片，其他不变"
    }


async def test_prepare_workdir_prunes_stale_template_files(monkeypatch, tmp_path):
    from app.agents.remotion import docker

    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_work_root", str(tmp_path))
    workdir = docker.workdir_for("ep-prune-test")
    components = workdir / "src" / "components"
    components.mkdir(parents=True)
    stale = components / "PaperCard.tsx"
    stale.write_text("// stale component", encoding="utf-8")
    shots = workdir / "src" / "shots"
    shots.mkdir(parents=True)
    generated = shots / "shot_0001.tsx"
    generated.write_text("// keep generated shot", encoding="utf-8")

    prepared = _prepare_workdir("ep-prune-test")

    assert not stale.exists()
    assert (prepared / "src" / "components" / "Stage.tsx").is_file()
    assert generated.read_text(encoding="utf-8") == "// keep generated shot"


def test_prepare_workdir_refreshes_mtime(monkeypatch, tmp_path):
    import os
    import time

    from app.agents.remotion import docker

    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_work_root", str(tmp_path))
    workdir = docker.workdir_for("ep-mtime-test")
    workdir.mkdir(parents=True)
    old = time.time() - 60 * 86400
    os.utime(workdir, (old, old))

    prepared = _prepare_workdir("ep-mtime-test")

    assert prepared.stat().st_mtime > time.time() - 60


async def test_failed_shot_removes_stale_code_and_root_entry(
    episode, session, monkeypatch, tmp_path
):
    from app.agents.remotion import docker

    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_work_root", str(tmp_path))
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    monkeypatch.setattr(
        "app.agents.remotion.service.build_llm", lambda: FailingRemotionLLM()
    )
    monkeypatch.setattr(
        "app.agents.remotion.docker.validate_workdir", lambda workdir: ""
    )
    monkeypatch.setattr(
        "app.agents.remotion.docker.image_digest", lambda: "sha256:test"
    )
    workdir = docker.workdir_for(ep["id"])
    stale = workdir / "src" / "shots" / "shot_0001.tsx"
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_text(
        "import {PaperCard} from '../components/PaperCard';\n"
        "export const Shot_0001 = () => <PaperCard text=\"x\" />;\n",
        encoding="utf-8",
    )

    _, node = await start_remotion_codegen(session, ep["id"])
    await session.commit()
    result = await generate_remotion_code(session, ep["id"], node.id)
    await session.commit()

    shot = await session.scalar(select(Shot).where(Shot.episode_id == ep["id"]))
    assert shot is not None
    assert shot.id in result["failures"]
    assert not stale.exists()
    root = (workdir / "src" / "Root.tsx").read_text(encoding="utf-8")
    assert "Shot_0001" not in root
    row = await session.scalar(
        select(RemotionShot).where(RemotionShot.episode_id == ep["id"])
    )
    assert row is not None
    assert row.status == "FAILED"


class FailingRemotionLLM:
    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        raise RuntimeError("model error")


async def test_generate_remotion_code_persists_component_and_meta(
    episode, session, monkeypatch
):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    monkeypatch.setattr(
        "app.agents.remotion.service.build_llm", lambda: FakeRemotionLLM()
    )
    monkeypatch.setattr(
        "app.agents.remotion.docker.validate_workdir", lambda workdir: ""
    )
    monkeypatch.setattr(
        "app.agents.remotion.docker.image_digest", lambda: "sha256:test"
    )

    episode_row = await session.get(Episode, ep["id"])
    _, node = await start_remotion_codegen(session, ep["id"])
    await session.commit()

    result = await generate_remotion_code(session, ep["id"], node.id)
    await session.commit()

    assert result["meta"]["enabled"] is True
    row = await session.scalar(
        select(RemotionShot).where(RemotionShot.episode_id == ep["id"])
    )
    assert row is not None
    assert row.status == "READY"
    assert row.composition_id == "Shot-0001"

    meta = episode_row.remotion_meta
    assert meta is not None
    assert meta["status"] == "ready"
    workdir = Path(meta["work_dir"])
    if not workdir.is_absolute():
        workdir = Path.cwd() / workdir
    assert (workdir / row.code_path).is_file()
    assert (workdir / "src" / "Root.tsx").is_file()
    root = (workdir / "src" / "Root.tsx").read_text(encoding="utf-8")
    assert "Shot_0001" in root
    assert "Shot_0001Frame" in root
    assert "StyleProvider" in root
    assert "claude-paper" in root
    assert "SubtitleTrack" in root
    assert "这是用于 Remotion 测试的一句台词" in root
    assert "durationInFrames={50}" in root


async def test_generate_applies_remotion_thinking_setting(
    episode, session, monkeypatch
):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    monkeypatch.setattr(settings, "remotion_thinking_enabled", True)
    monkeypatch.setattr(settings, "remotion_reasoning_effort", "high")
    monkeypatch.setattr(settings, "remotion_shot_max_tokens", 1000)
    monkeypatch.setattr(settings, "remotion_thinking_token_budget", 500)
    llm = ThinkingCaptureRemotionLLM()
    monkeypatch.setattr("app.agents.remotion.service.build_llm", lambda: llm)
    monkeypatch.setattr(
        "app.agents.remotion.docker.validate_workdir", lambda workdir: ""
    )
    monkeypatch.setattr(
        "app.agents.remotion.docker.image_digest", lambda: "sha256:test"
    )

    _, node = await start_remotion_codegen(session, ep["id"])
    await session.commit()
    await generate_remotion_code(session, ep["id"], node.id)
    await session.commit()

    assert llm.calls == [((True, "high"), 1500)]


async def test_generate_uses_non_thinking_first_then_thinking_on_retry(
    episode, session, monkeypatch
):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    monkeypatch.setattr(settings, "remotion_thinking_enabled", False)
    monkeypatch.setattr(settings, "remotion_retry_thinking_enabled", True)
    monkeypatch.setattr(settings, "remotion_retry_reasoning_effort", "low")
    monkeypatch.setattr(settings, "remotion_shot_max_tokens", 1000)
    monkeypatch.setattr(settings, "remotion_thinking_token_budget", 500)
    llm = ThinkingCaptureRemotionLLM(fail_first=True)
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

    assert result["failures"] == {}
    assert llm.calls == [((False, None), 1000), ((True, "low"), 1500)]


async def test_generate_retries_truncated_with_compact_feedback(
    episode, session, monkeypatch
):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    llm = TruncateOnceRemotionLLM()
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

    assert result["meta"]["enabled"] is True
    assert len(llm.users) == 2
    assert "max_tokens" in llm.users[1]
    assert "7000" in llm.users[1]


async def test_generate_retries_layout_policy_with_safe_area_feedback(
    episode, session, monkeypatch
):
    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    llm = LayoutRetryRemotionLLM()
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

    assert result["meta"]["enabled"] is True
    assert len(llm.users) == 2
    assert "x ≥ 840" in llm.users[1]


async def test_rerender_allowed_in_rendering_without_active_render(
    episode, session
):
    from app.render.service import rerender_episode

    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    episode_row = await session.get(Episode, ep["id"])
    shot = await session.scalar(
        select(Shot).where(Shot.episode_id == ep["id"])
    )
    episode_row.remotion_meta = {
        "enabled": True,
        "work_dir": "tmp/remotion/test",
        "version": "4.0.539",
        "image_digest": "sha256:test",
        "shots": {
            shot.id: {
                "status": "READY",
                "composition_id": "Shot_0001",
                "code_hash": "abc",
            }
        },
    }
    episode_row.status = EpisodeStatus.RENDERING
    episode_row.current_node = None
    await session.commit()

    episode_row, node = await rerender_episode(session, ep["id"])
    await session.commit()
    assert node.node_key == "render.episode"
    assert episode_row.current_node == "render.episode"


async def test_render_spec_uses_remotion_when_meta_ready(
    episode, session, monkeypatch
):
    from app.agents.storyboard.render_spec import build_episode_render_spec

    _, ep = episode
    await seed_ready_episode(session, ep["id"])
    episode_row = await session.get(Episode, ep["id"])
    shot = await session.scalar(
        select(Shot).where(Shot.episode_id == ep["id"])
    )
    episode_row.remotion_meta = {
        "enabled": True,
        "work_dir": "tmp/remotion/test",
        "version": "4.0.539",
        "image_digest": "sha256:test",
        "shots": {
            shot.id: {
                "status": "READY",
                "composition_id": "Shot_0001",
                "code_hash": "abc",
            }
        },
    }
    await session.commit()

    spec = await build_episode_render_spec(session, episode_row)
    assert spec.renderer == "remotion"
    assert spec.remotion is not None
    assert spec.remotion.shots[shot.id].code_hash == "abc"

    from app.render.tasks import shot_render_hash
    from app.render.timeline import build_timeline

    item = build_timeline(spec).shots[0]
    base = shot_render_hash(spec, item)
    spec.remotion.shots[shot.id].code_hash = "def"
    assert shot_render_hash(spec, item) != base
