from __future__ import annotations

from pathlib import Path
import re
from types import SimpleNamespace

from sqlalchemy import select

from app.agents.remotion.prompts import load_style_guide
from app.agents.remotion.service import (
    _root_source,
    _shot_payload,
    generate_remotion_code,
    start_remotion_codegen,
)
from app.agents.remotion.styles import (
    effective_style,
    list_styles,
    normalize_style_ids,
    ordered_style_groups,
)
from app.core.config import get_settings
from app.models.core import (
    Episode,
    EpisodeStatus,
    OutboxEvent,
    RemotionShot,
    ScriptLine,
    Shot,
)
from app.render.models import (
    EpisodeSpec,
    RemotionRenderSpec,
    RemotionShotSpec,
    ShotSpec,
)
from app.render.tasks import shot_render_hash
from app.render.timeline import build_timeline


async def seed_shots_with_groups(
    session, episode_id: str, groups: list[str | None]
) -> list[Shot]:
    session.add(
        ScriptLine(
            episode_id=episode_id,
            seq=1,
            speaker="roxy",
            section="问题",
            text="这是一句用于风格测试的台词",
            char_count=13,
        )
    )
    await session.flush()
    line = await session.scalar(
        select(ScriptLine).where(ScriptLine.episode_id == episode_id)
    )
    shots: list[Shot] = []
    for seq, group in enumerate(groups, start=1):
        shot = Shot(
            episode_id=episode_id,
            script_line_id=line.id,
            seq=seq,
            duration_ms=2000,
            card_type="pure_text",
            card_payload={"text": f"测试镜头 {seq}"},
            character_image="character_packs/placeholder/character.png",
            character_position="left",
            bg="paper",
            continuity_group=group,
        )
        session.add(shot)
        await session.flush()
        shots.append(shot)
    return shots


def add_ready_remotion_rows(session, episode: Episode, shots: list[Shot]) -> None:
    meta_shots = {}
    for shot in shots:
        composition_id = f"Shot-{shot.seq:04d}"
        session.add(
            RemotionShot(
                episode_id=episode.id,
                shot_id=shot.id,
                composition_id=composition_id,
                code_hash="abc",
                code_path=f"src/shots/shot_{shot.seq:04d}.tsx",
                input_hash="input",
                status="READY",
                attempts=1,
                prompt_hash="prompt",
                model="test",
                image_digest="sha256:test",
            )
        )
        meta_shots[shot.id] = {
            "status": "READY",
            "composition_id": composition_id,
            "code_hash": "abc",
        }
    episode.status = EpisodeStatus.READY
    episode.remotion_meta = {
        "enabled": True,
        "status": "ready",
        "shots": meta_shots,
    }


async def test_list_styles_includes_15_mg_styles_and_claude_default(client):
    response = await client.get("/api/v1/styles")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["default_style_id"] == "claude-paper"
    assert len(body["styles"]) == 16
    ids = {style["id"] for style in body["styles"]}
    assert {
        "claude-paper",
        "flat-vector",
        "line-art",
        "hud",
        "pixel-art",
        "aurora-glass",
    } <= ids
    for style in body["styles"]:
        assert style["name"] and style["tagline"] and style["palette"]
        assert style["preview"].startswith("/styles/")


def test_every_style_guide_exists():
    for style in list_styles():
        guide = load_style_guide(style.id).strip()
        assert guide
        assert "背景与文字" in guide
        assert "PaperCard" not in guide
        assert "card_style" not in guide
        assert "不套统一卡片组件" in guide
        assert any(
            token in guide for token in ("FONT_FAMILY", "FONT_SERIF", "FONT_MONO")
        )
    assert load_style_guide("claude-paper").strip()


def test_remotion_fonts_use_simplified_chinese_glyphs():
    root = Path(__file__).resolve().parents[1]
    theme = (root / "infra/remotion/template/src/theme.ts").read_text(
        encoding="utf-8"
    )
    assert '"Noto Sans CJK SC"' in theme
    assert '"Noto Serif CJK SC"' in theme
    assert '"Noto Sans Mono CJK SC"' in theme
    assert "FONT_MONO" in theme
    dockerfile = (root / "infra/remotion/Dockerfile").read_text(encoding="utf-8")
    assert "infra/remotion/fonts.conf" in dockerfile
    fontconfig = (root / "infra/remotion/fonts.conf").read_text(encoding="utf-8")
    for name in (
        "Noto Sans CJK SC",
        "Noto Serif CJK SC",
        "Noto Sans Mono CJK SC",
    ):
        assert name in fontconfig


def test_normalize_style_ids_keeps_order_and_drops_unknown():
    assert normalize_style_ids(["hud", "flat-vector", "hud", "unknown"]) == [
        "hud",
        "flat-vector",
    ]


async def test_set_style_before_script_confirm_is_rejected(client, episode):
    _, ep = episode
    response = await client.put(
        f"/api/v1/episodes/{ep['id']}/style",
        json={"style_ids": ["hud"]},
    )
    assert response.status_code == 409
    assert "确认脚本" in response.json()["detail"]


async def test_set_multiple_styles_after_script_confirm(client, episode, session):
    _, ep = episode
    row = await session.get(Episode, ep["id"])
    row.status = EpisodeStatus.STORYBOARDING
    await session.commit()

    invalid = await client.put(
        f"/api/v1/episodes/{ep['id']}/style",
        json={"style_ids": ["hud", "not-a-style"]},
    )
    assert invalid.status_code == 400

    response = await client.put(
        f"/api/v1/episodes/{ep['id']}/style",
        json={"style_ids": ["hud", "flat-vector", "hud"]},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["style_ids"] == ["hud", "flat-vector"]
    assert body["group_styles"] == {}


async def test_style_groups_and_group_assignment(client, episode, session):
    _, ep = episode
    shots = await seed_shots_with_groups(session, ep["id"], ["g1", "g1", None])
    row = await session.get(Episode, ep["id"])
    row.status = EpisodeStatus.STORYBOARDING
    row.style_ids = ["flat-vector", "hud"]
    await session.commit()

    state = await client.get(f"/api/v1/episodes/{ep['id']}/style")
    assert state.status_code == 200, state.text
    body = state.json()
    assert body["style_ids"] == ["flat-vector", "hud"]
    assert len(body["groups"]) == 2
    g1, single = body["groups"]
    assert g1["key"] == "g1" and g1["label"] == "g1"
    assert g1["shot_ids"] == [shots[0].id, shots[1].id]
    assert g1["shot_seqs"] == [1, 2]
    assert g1["style_id"] == "flat-vector"
    assert single["key"] == f"shot:{shots[2].id}"
    assert single["label"] == "单镜头 #3"
    assert single["shot_seqs"] == [3]
    assert single["style_id"] == "hud"

    not_selected = await client.put(
        f"/api/v1/episodes/{ep['id']}/style/group",
        json={"group_key": "g1", "style_id": "pixel-art"},
    )
    assert not_selected.status_code == 400

    missing = await client.put(
        f"/api/v1/episodes/{ep['id']}/style/group",
        json={"group_key": "missing", "style_id": "hud"},
    )
    assert missing.status_code == 404

    response = await client.put(
        f"/api/v1/episodes/{ep['id']}/style/group",
        json={"group_key": "g1", "style_id": "hud"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["group_styles"] == {"g1": "hud"}

    state = await client.get(f"/api/v1/episodes/{ep['id']}/style")
    groups = {group["key"]: group for group in state.json()["groups"]}
    assert groups["g1"]["style_id"] == "hud"
    assert groups[f"shot:{shots[2].id}"]["style_id"] == "hud"


async def test_style_list_change_does_not_regenerate_and_keeps_groups(
    client, episode, session
):
    _, ep = episode
    shots = await seed_shots_with_groups(session, ep["id"], ["g1", "g1", "g2"])
    row = await session.get(Episode, ep["id"])
    row.style_ids = ["flat-vector"]
    add_ready_remotion_rows(session, row, shots)
    await session.commit()

    response = await client.put(
        f"/api/v1/episodes/{ep['id']}/style",
        json={"style_ids": ["flat-vector", "hud"]},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["style_ids"] == ["flat-vector", "hud"]
    assert body["group_styles"] == {"g1": "flat-vector", "g2": "flat-vector"}
    assert body["current_node"] is None
    assert body["remotion_meta"]["status"] == "ready"
    event = await session.scalar(
        select(OutboxEvent).where(OutboxEvent.event_type == "remotion.generate")
    )
    assert event is None


async def test_group_style_change_regenerates_only_that_group(
    client, episode, session
):
    _, ep = episode
    shots = await seed_shots_with_groups(session, ep["id"], ["g1", "g1", "g2"])
    row = await session.get(Episode, ep["id"])
    row.style_ids = ["flat-vector", "hud"]
    row.group_styles = {"g1": "flat-vector", "g2": "flat-vector"}
    add_ready_remotion_rows(session, row, shots)
    await session.commit()

    response = await client.put(
        f"/api/v1/episodes/{ep['id']}/style/group",
        json={"group_key": "g1", "style_id": "hud"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["group_styles"]["g1"] == "hud"
    assert body["current_node"] == "remotion.generate"

    event = await session.scalar(
        select(OutboxEvent).where(OutboxEvent.event_type == "remotion.generate")
    )
    assert event is not None
    assert event.payload["shot_ids"] == [shots[0].id, shots[1].id]
    assert event.payload["auto_render"] is True


async def test_group_styles_batch_save_regenerates_all_changed_groups_once(
    client, episode, session
):
    _, ep = episode
    shots = await seed_shots_with_groups(session, ep["id"], ["g1", "g1", "g2"])
    row = await session.get(Episode, ep["id"])
    row.style_ids = ["flat-vector", "hud", "line-art"]
    row.group_styles = {"g1": "flat-vector", "g2": "flat-vector"}
    add_ready_remotion_rows(session, row, shots)
    row.remotion_meta = {
        **row.remotion_meta,
        "group_styles": {"g1": "flat-vector", "g2": "flat-vector"},
    }
    await session.commit()

    # 保存未变化的风格不生成任务
    same = await client.put(
        f"/api/v1/episodes/{ep['id']}/style/groups",
        json={"group_styles": {"g1": "flat-vector", "g2": "flat-vector"}},
    )
    assert same.status_code == 200, same.text
    assert same.json()["current_node"] is None
    assert (
        await session.scalar(
            select(OutboxEvent).where(OutboxEvent.event_type == "remotion.generate")
        )
        is None
    )

    response = await client.put(
        f"/api/v1/episodes/{ep['id']}/style/groups",
        json={"group_styles": {"g1": "hud", "g2": "line-art"}},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["group_styles"] == {"g1": "hud", "g2": "line-art"}
    assert body["current_node"] == "remotion.generate"

    events = list(
        await session.scalars(
            select(OutboxEvent).where(OutboxEvent.event_type == "remotion.generate")
        )
    )
    assert len(events) == 1
    assert sorted(events[0].payload["shot_ids"]) == sorted(
        [shots[0].id, shots[1].id, shots[2].id]
    )
    assert events[0].payload["auto_render"] is True


class StyleAwareLLM:
    def __init__(self) -> None:
        self.users: list[str] = []

    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        self.users.append(user)
        name = re.findall(r'"component_name":\s*"(Shot_\d+)"', user)[-1]
        seq = int(name.split("_")[1])
        code = f"""import {{spring, useCurrentFrame, useVideoConfig}} from 'remotion';
import {{Stage}} from '../components/Stage';
import {{Character}} from '../components/Character';
import {{SafeContent, Headline}} from '../components/typography';
import {{useEpisodeStyle}} from '../components/StyleTheme';

export const {name} = () => {{
  const frame = useCurrentFrame();
  const {{fps}} = useVideoConfig();
  const t = useEpisodeStyle().tokens;
  const enter = spring({{frame, fps, config: {{damping: 14, stiffness: 110}}}});
  const idle = Math.sin(frame / 18) * 6;
  return (
    <Stage>
      <Character
        src="assets/character.png"
        side="left"
        offsetX={{(1 - enter) * -420 + idle}}
        opacity={{Math.min(1, enter * 1.5)}}
        scale={{0.94 + enter * 0.06}}
        rotate={{(1 - enter) * -2}}
      />
      <SafeContent characterSide="left">
        <Headline
          size="headline"
          style={{{{position: 'absolute', left: 0, top: 40, width: 820,
            color: t.ink, opacity: enter,
            transform: `translateY(${{(1 - enter) * -140}}px)`}}}}
        >
          风格测试
        </Headline>
      </SafeContent>
    </Stage>
  );
}};
"""
        return {
            "schema_version": "1",
            "component_name": name,
            "code": code,
            "summary": f"style shot {seq}",
        }


async def test_codegen_uses_style_per_group(
    episode, session, monkeypatch
):
    _, ep = episode
    session.add_all(
        [
            ScriptLine(
                episode_id=ep["id"],
                seq=1,
                speaker="roxy",
                section="问题",
                text="第一句用于多风格测试的台词",
                char_count=13,
            ),
            ScriptLine(
                episode_id=ep["id"],
                seq=2,
                speaker="roxy",
                section="解决",
                text="第二句用于多风格测试的台词",
                char_count=13,
            ),
        ]
    )
    await session.flush()
    lines = list(
        await session.scalars(
            select(ScriptLine)
            .where(ScriptLine.episode_id == ep["id"])
            .order_by(ScriptLine.seq)
        )
    )
    for seq, (line, group) in enumerate(zip(lines, ["g1", "g2"]), start=1):
        session.add(
            Shot(
                episode_id=ep["id"],
                script_line_id=line.id,
                seq=seq,
                duration_ms=2000,
                card_type="pure_text",
                card_payload={"text": f"镜头 {seq}"},
                character_image="character_packs/placeholder/character.png",
                character_position="left",
                bg="paper",
                continuity_group=group,
            )
        )
    row = await session.get(Episode, ep["id"])
    row.style_ids = ["flat-vector", "hud"]
    row.status = EpisodeStatus.READY
    await session.commit()

    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    llm = StyleAwareLLM()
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
    assert result["meta"]["style_ids"] == ["flat-vector", "hud"]
    assert result["meta"]["group_styles"] == {"g1": "flat-vector", "g2": "hud"}
    workdir = Path(result["meta"]["work_dir"])
    if not workdir.is_absolute():
        workdir = Path.cwd() / workdir
    root = (workdir / "src" / "Root.tsx").read_text(encoding="utf-8")
    assert 'styleId={"flat-vector"}' in root
    assert 'styleId={"hud"}' in root
    assert any(
        '"id": "flat-vector"' in user
        and load_style_guide("flat-vector").strip() in user
        for user in llm.users
    )
    assert any(
        '"id": "hud"' in user and load_style_guide("hud").strip() in user
        for user in llm.users
    )


def test_ordered_style_groups_round_robin_and_saved_override():
    shots = [
        SimpleNamespace(id="s1", seq=1, continuity_group="g1"),
        SimpleNamespace(id="s2", seq=2, continuity_group="g1"),
        SimpleNamespace(id="s3", seq=3, continuity_group="g2"),
        SimpleNamespace(id="s4", seq=4, continuity_group=None),
    ]
    groups = ordered_style_groups(shots, ["flat-vector", "hud"], {"g2": "hud"})
    assert [g["key"] for g in groups] == ["g1", "g2", "shot:s4"]
    assert [g["style_id"] for g in groups] == ["flat-vector", "hud", "flat-vector"]
    empty = ordered_style_groups(shots, [])
    assert all(g["style_id"] == "claude-paper" for g in empty)


def test_root_source_uses_style_per_shot():
    rows = [SimpleNamespace(shot_id="s1"), SimpleNamespace(shot_id="s2")]
    shot_by_id = {
        "s1": SimpleNamespace(seq=1),
        "s2": SimpleNamespace(seq=2),
    }
    root = _root_source(
        rows,
        shot_by_id,
        {"s1": 25, "s2": 25},
        SimpleNamespace(fps=25, width=1920, height=1080),
        {},
        {"s1": "hud", "s2": "pixel-art"},
    )
    assert 'styleId={"hud"}' in root
    assert 'styleId={"pixel-art"}' in root


def test_shot_payload_and_cache_key_follow_style():
    spec = EpisodeSpec(
        title="测试",
        section_labels=["问题"],
        background="bg.png",
        floor="floor.png",
        shots=[
            ShotSpec(
                shot_id="s1",
                seq=1,
                section="问题",
                narration="蓝光波长短，容易被散射。",
                duration_ms=3000,
            )
        ],
    )
    item = build_timeline(spec).shots[0]
    payload = _shot_payload(
        item,
        spec=spec,
        mapped={},
        checksums={},
        previous_tail="",
    )
    assert payload["style"]["id"] == "claude-paper"
    payload = _shot_payload(
        item,
        spec=spec,
        mapped={},
        checksums={},
        previous_tail="",
        style=effective_style("hud"),
    )
    assert payload["style"]["id"] == "hud"

    spec.remotion = RemotionRenderSpec(
        work_dir="tmp/remotion/test",
        version="4.0.539",
        shots={
            "s1": RemotionShotSpec(
                composition_id="Shot-0001", code_hash="abc", style_id="hud"
            )
        },
    )
    base = shot_render_hash(spec, item)
    spec.remotion.shots["s1"].style_id = "pixel-art"
    assert shot_render_hash(spec, item) != base
