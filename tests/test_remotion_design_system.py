from __future__ import annotations

import re
from pathlib import Path

import pytest
from sqlalchemy import select

from app.agents.remotion.docker import RemotionDockerError
from app.agents.remotion.patterns import PATTERN_IDS
from app.agents.remotion.prompts import load_pattern
from app.agents.remotion.service import (
    RemotionError,
    RemotionPolicyError,
    _check_design_system,
    _check_sequence_timing,
    _shot_payload,
    generate_remotion_code,
    start_remotion_codegen,
)
from app.core.config import get_settings
from app.models.core import (
    Episode,
    EpisodeStatus,
    RemotionShot,
    ScriptLine,
    Shot,
)
from app.render.models import EpisodeSpec, ShotLineSpec, ShotSpec
from app.render.timeline import build_timeline


VALID_CODE = """import {spring, useCurrentFrame, useVideoConfig} from 'remotion';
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


def test_design_system_accepts_valid_code_and_whitelisted_values():
    _check_design_system(VALID_CODE)
    allowed = VALID_CODE.replace(
        "color: t.ink}",
        "color: '#fff', borderColor: '#000000', backgroundColor: '#ffffff', fontSize: 34}",
    )
    _check_design_system(allowed)


def test_design_system_ignores_comments():
    commented = VALID_CODE.replace(
        "export const Shot_0001",
        "// #ff00aa fontFamily: 'PingFang SC' fontSize: 52\nexport const Shot_0001",
    )
    _check_design_system(commented)


@pytest.mark.parametrize(
    ("old", "new", "match"),
    [
        ("const t = useEpisodeStyle().tokens;", "const t = {ink: 'black'};", "tokens"),
        (
            "import {SafeContent, Headline} from '../components/typography';\n",
            "",
            "typography",
        ),
        (
            "import {Stage} from '../components/Stage';\n",
            "",
            "Stage",
        ),
        ("color: t.ink", "color: '#ff00aa'", "裸 hex"),
        (
            "color: t.ink",
            "color: t.ink, fontFamily: 'PingFang SC'",
            "fontFamily",
        ),
        ("color: t.ink", "color: t.ink, fontSize: 52", "随意字号"),
    ],
)
def test_design_system_rejects_policy_violations(old, new, match):
    broken = VALID_CODE.replace(old, new)
    with pytest.raises(RemotionPolicyError, match=match):
        _check_design_system(broken)


def test_sequence_timing_requires_sequence_for_multiline_shots():
    payload = {
        "line_timings": [
            {"index": 1, "start_frame": 0, "end_frame": 30},
            {"index": 2, "start_frame": 30, "end_frame": 60},
        ]
    }
    with pytest.raises(RemotionPolicyError, match="Sequence"):
        _check_sequence_timing("export const Shot_0001 = () => null;", payload)
    _check_sequence_timing(
        "export const Shot_0001 = () => <Sequence from={0} />;", payload
    )
    single = {"line_timings": [{"index": 1, "start_frame": 0, "end_frame": 30}]}
    _check_sequence_timing("export const Shot_0001 = () => null;", single)
    with pytest.raises(RemotionPolicyError, match="line_timings"):
        _check_sequence_timing(
            "const f = line_timings[0].start_frame; export const Shot_0001 = () => <Sequence from={f} />;",
            payload,
        )


def test_shot_payload_injects_line_timings():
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
                narration="第一句。第二句。",
                duration_ms=2500,
                lines=[
                    ShotLineSpec(
                        line_id="l1", seq=1, text="第一句。", duration_ms=1000
                    ),
                    ShotLineSpec(
                        line_id="l2", seq=2, text="第二句。", duration_ms=1000
                    ),
                ],
            )
        ],
    )
    item = build_timeline(spec).shots[0]
    payload = _shot_payload(
        item, spec=spec, mapped={}, checksums={}, previous_tail=""
    )
    timings = payload["line_timings"]
    assert [t["index"] for t in timings] == [1, 2]
    assert [t["line_id"] for t in timings] == ["l1", "l2"]
    assert [t["text"] for t in timings] == ["第一句。", "第二句。"]
    assert timings[0]["start_ms"] == 0
    assert timings[0]["end_ms"] == 1250
    assert timings[0]["start_frame"] == 0
    assert timings[0]["end_frame"] == 31
    assert timings[0]["duration_frames"] == 31
    assert timings[1]["start_ms"] == 1250
    assert timings[1]["end_ms"] == 2500
    assert timings[1]["start_frame"] == 31
    assert timings[1]["end_frame"] == item.frame_count == 62
    assert timings[1]["duration_frames"] == 31


def test_style_guides_document_design_system_constraints():
    guides = sorted(Path("prompts/remotion/styles").glob("*.md"))
    assert len(guides) == 16
    for path in guides:
        text = path.read_text(encoding="utf-8")
        assert "设计系统与排版硬约束" in text, path.name
        assert "useEpisodeStyle().tokens" in text, path.name


def test_pattern_golden_examples_pass_design_system_and_sequence_checks():
    for pattern_id in PATTERN_IDS:
        doc = load_pattern(pattern_id)
        match = re.search(r"```tsx\n(.*?)```", doc, re.S)
        assert match, pattern_id
        code = match.group(1)
        _check_design_system(code)
        _check_sequence_timing(
            code,
            {"line_timings": [{}, {}, {}]},
        )
        assert "<Sequence" in code, pattern_id


class CountingCodeLLM:
    def __init__(self) -> None:
        self.users: list[str] = []

    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        self.users.append(user)
        match = re.search(r'"component_name":\s*"(Shot_\d+)"', user)
        name = match.group(1) if match else "Shot_0001"
        return {
            "schema_version": "1",
            "component_name": name,
            "code": VALID_CODE.replace("Shot_0001", name),
            "summary": "test shot",
        }


async def _seed_episode(session, episode_id: str, shot_count: int = 1) -> None:
    lines = [
        ScriptLine(
            episode_id=episode_id,
            seq=index,
            speaker="roxy",
            section="问题",
            text=f"这是第{index}句用于测试的台词",
            char_count=12,
        )
        for index in range(1, shot_count + 1)
    ]
    session.add_all(lines)
    await session.flush()
    session.add_all(
        [
            Shot(
                episode_id=episode_id,
                script_line_id=line.id,
                seq=index,
                duration_ms=2000,
                card_type="pure_text",
                card_payload={"text": "测试"},
                character_image="character_packs/placeholder/character.png",
                character_position="left",
                bg="paper",
            )
            for index, line in enumerate(lines, start=1)
        ]
    )
    row = await session.get(Episode, episode_id)
    row.status = EpisodeStatus.READY
    await session.commit()


async def _setup_codegen(episode, session, monkeypatch, llm):
    _, ep = episode
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    monkeypatch.setattr(settings, "remotion_layout_probe_enabled", True)
    monkeypatch.setattr(settings, "remotion_probe_frames", "0.92")
    monkeypatch.setattr("app.agents.remotion.service.build_llm", lambda: llm)
    monkeypatch.setattr(
        "app.agents.remotion.docker.validate_workdir", lambda workdir: ""
    )
    monkeypatch.setattr(
        "app.agents.remotion.docker.image_digest", lambda: "sha256:test"
    )
    _, node = await start_remotion_codegen(session, ep["id"])
    await session.commit()
    return ep, node


async def test_probe_failure_retries_with_guidance_and_recovers(
    episode, session, monkeypatch
):
    await _seed_episode(session, episode[1]["id"])
    llm = CountingCodeLLM()
    ep, node = await _setup_codegen(episode, session, monkeypatch, llm)
    calls = {"probe": 0}

    def fake_probe(workdir, *, frames=None):
        calls["probe"] += 1
        assert frames == "0.92"
        if calls["probe"] == 1:
            raise RemotionDockerError(
                "[probe] shot_0001 frame=0.92: 文字重叠 「A」与「B」\n"
                "PROBE_FAILED count=1"
            )
        return "PROBE_OK compositions=1 frames=0.92"

    monkeypatch.setattr("app.agents.remotion.docker.probe_workdir", fake_probe)

    result = await generate_remotion_code(session, ep["id"], node.id)
    await session.commit()

    assert calls["probe"] == 2
    assert len(llm.users) == 2
    assert "布局探针检查失败" in llm.users[1]
    assert "文字重叠" in llm.users[1]
    assert "SafeContent" in llm.users[1]
    assert result["meta"]["enabled"] is True
    assert result["failures"] == {}
    row = await session.scalar(
        select(RemotionShot).where(RemotionShot.episode_id == ep["id"])
    )
    assert row is not None
    assert row.status == "READY"
    assert row.error is None


async def test_probe_persistent_failure_marks_shot_failed(
    episode, session, monkeypatch
):
    await _seed_episode(session, episode[1]["id"])
    llm = CountingCodeLLM()
    ep, node = await _setup_codegen(episode, session, monkeypatch, llm)
    calls = {"probe": 0}

    def fake_probe(workdir, *, frames=None):
        calls["probe"] += 1
        raise RemotionDockerError(
            "[probe] shot_0001 frame=0.92: 文字重叠 「A」与「B」\n"
            "PROBE_FAILED count=1"
        )

    monkeypatch.setattr("app.agents.remotion.docker.probe_workdir", fake_probe)

    with pytest.raises(RemotionError, match="layout probe"):
        await generate_remotion_code(session, ep["id"], node.id)

    assert calls["probe"] == 3
    assert len(llm.users) == 3
    row = await session.scalar(
        select(RemotionShot).where(RemotionShot.episode_id == ep["id"])
    )
    assert row is not None
    assert row.status == "FAILED"
    assert "布局探针未通过" in (row.error or "")
    assert "文字重叠" in (row.error or "")


async def test_probe_partial_failure_keeps_unaffected_shot_ready(
    episode, session, monkeypatch
):
    await _seed_episode(session, episode[1]["id"], shot_count=2)
    llm = CountingCodeLLM()
    ep, node = await _setup_codegen(episode, session, monkeypatch, llm)
    calls = {"probe": 0}

    def fake_probe(workdir, *, frames=None):
        calls["probe"] += 1
        raise RemotionDockerError(
            "[probe] shot_0001 frame=0.92: 图形与角色重叠 「面板」\n"
            "PROBE_FAILED count=1"
        )

    monkeypatch.setattr("app.agents.remotion.docker.probe_workdir", fake_probe)

    result = await generate_remotion_code(session, ep["id"], node.id)
    await session.commit()

    assert calls["probe"] == 3
    rows = list(
        await session.scalars(
            select(RemotionShot).where(RemotionShot.episode_id == ep["id"])
        )
    )
    by_comp = {row.composition_id: row for row in rows}
    assert by_comp["Shot-0001"].status == "FAILED"
    assert "布局探针未通过" in (by_comp["Shot-0001"].error or "")
    assert by_comp["Shot-0002"].status == "READY"
    assert by_comp["Shot-0002"].error is None
    assert result["meta"]["enabled"] is False
    assert result["meta"]["status"] == "partial"
    assert list(result["failures"].keys()) == [by_comp["Shot-0001"].shot_id]
    workdir = Path(result["meta"]["work_dir"])
    if not workdir.is_absolute():
        workdir = Path.cwd() / workdir
    root = (workdir / "src" / "Root.tsx").read_text(encoding="utf-8")
    assert "Shot-0001" not in root
    assert "Shot-0002" in root
