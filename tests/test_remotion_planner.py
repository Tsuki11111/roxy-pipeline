from __future__ import annotations

import asyncio
import re

import pytest
from sqlalchemy import select

from app.agents.remotion.patterns import PATTERN_IDS
from app.agents.remotion.planner import (
    VisualPlanError,
    fallback_visual_plan,
    generate_visual_plan,
    plan_input_hash,
    validate_visual_plan,
)
from app.agents.remotion.prompts import (
    load_pattern,
    patterns_hash,
    plan_prompt_hash,
    prompt_hash,
)
from app.agents.remotion.service import (
    RemotionPolicyError,
    _check_motifs,
    _generate_one,
    _shot_payload,
    generate_remotion_code,
    start_remotion_codegen,
)
from app.core.config import get_settings
from app.providers.llm import current_thinking_override
from app.models.core import (
    Episode,
    EpisodeStatus,
    NodeStatus,
    ScriptLine,
    Shot,
)
from app.render.models import EpisodeSpec, ShotLineSpec, ShotSpec
from app.render.timeline import build_timeline


CONTEXT = {
    "title": "什么是 Agent Infra",
    "topic": "网关与并发",
    "summary": "讲解请求如何进入网关并提升并发。",
    "outline": '[{"title": "问题"}]',
}


def _valid_plan_dict(
    seqs: list[int], *, motif: bool = True, patterns: list[str] | None = None
) -> dict:
    motifs = (
        [
            {
                "id": "core",
                "name": "核心网关",
                "appearance": "六边形核心节点 + 中心脉冲",
                "color_role": "accent",
            }
        ]
        if motif
        else []
    )
    motif_ids = ["core"] if motif else []
    return {
        "version": 1,
        "throughline": "请求穿过网关的旅程",
        "motifs": motifs,
        "sections": [
            {"section": "问题", "key_visual": "请求进入网关", "motif_ids": motif_ids}
        ],
        "shots": [
            {
                "seq": seq,
                "role": "讲解",
                "pattern": (
                    patterns[index]
                    if patterns is not None and index < len(patterns)
                    else PATTERN_IDS[(seq - 1) % len(PATTERN_IDS)]
                ),
                "visual_concept": f"镜头 {seq} 的具体画面",
                "must_show": ["请求箭头", "核心网关"],
                "motif_ids": motif_ids,
                "text_policy": "short",
                "layout": {
                    "primary": "x=900..1460, y=160..640：主体网关与请求装置",
                    "secondary": "x=1480..1760, y=220..620：辅助节点",
                    "annotation": "x=900..1760, y=680..900：短标题与注释",
                    "text_hierarchy": [
                        "主标题 title 84px",
                        "关键句 body 34px",
                        "标签 caption 24px",
                    ],
                },
                "motion_beats": [
                    {
                        "line": 1,
                        "action": f"镜头 {seq} 第 1 句：主体装置入场并点亮关键元素",
                        "transition": "横向冲入 + 缩放冲击",
                    }
                ],
            }
            for index, seq in enumerate(seqs)
        ],
    }


def test_all_patterns_have_docs_and_hashes():
    for pattern_id in PATTERN_IDS:
        doc = load_pattern(pattern_id)
        assert doc.strip()
        assert pattern_id in doc
    assert len(prompt_hash()) == 64
    assert len(plan_prompt_hash()) == 64
    assert len(patterns_hash()) == 64


def test_validate_plan_normalizes_and_enforces_variety():
    data = _valid_plan_dict([1, 2, 3])
    data["shots"][0]["pattern"] = "pipeline"
    data["shots"][1]["pattern"] = "pipeline"
    data["shots"][2]["pattern"] = "pipeline"
    data["shots"][0]["text_policy"] = "verbose"
    data["motifs"][0]["color_role"] = "primary"
    data["shots"][0]["must_show"] = [" 请求箭头 ", "请求箭头", "核心网关", "a", "b", "c", "d"]

    plan = validate_visual_plan(data, [1, 2, 3])

    assert [shot.seq for shot in plan.shots] == [1, 2, 3]
    assert plan.shots[2].pattern != "pipeline"
    assert plan.shots[0].text_policy == "short"
    assert plan.motifs[0].color_role == "accent"
    assert plan.shots[0].must_show == ["请求箭头", "核心网关", "a", "b", "c"]
    assert plan.version == 1


def test_validate_plan_rejects_missing_or_unknown_items():
    with pytest.raises(VisualPlanError, match="缺少镜头"):
        validate_visual_plan(_valid_plan_dict([1]), [1, 2])
    with pytest.raises(VisualPlanError, match="未知构图模式"):
        data = _valid_plan_dict([1])
        data["shots"][0]["pattern"] = "not-a-pattern"
        validate_visual_plan(data, [1])
    with pytest.raises(VisualPlanError, match="未定义母题"):
        data = _valid_plan_dict([1], motif=False)
        data["shots"][0]["motif_ids"] = ["core"]
        validate_visual_plan(data, [1])
    with pytest.raises(VisualPlanError, match="母题 id 重复"):
        data = _valid_plan_dict([1])
        data["motifs"].append(dict(data["motifs"][0]))
        validate_visual_plan(data, [1])


def test_fallback_plan_is_deterministic_and_covers_all_shots():
    shot_infos = [
        {
            "seq": 1,
            "section": "问题",
            "narration": "请求先进入网关，然后依次分发到各个服务",
            "has_character": True,
        },
        {
            "seq": 2,
            "section": "问题",
            "narration": "以前需要同步等待，现在可以异步处理",
            "has_character": False,
        },
        {
            "seq": 3,
            "section": "解决",
            "narration": "并发提升到 87%，延迟降低 3 倍",
            "has_character": True,
        },
        {
            "seq": 4,
            "section": "解决",
            "narration": "总结这套架构的核心组成",
            "has_character": False,
        },
    ]
    first = fallback_visual_plan(CONTEXT, shot_infos)
    second = fallback_visual_plan(CONTEXT, shot_infos)
    assert first.model_dump() == second.model_dump()
    assert [shot.seq for shot in first.shots] == [1, 2, 3, 4]
    assert all(shot.pattern in PATTERN_IDS for shot in first.shots)
    assert first.shots[0].pattern == "pipeline"
    assert first.shots[1].pattern == "metaphor-scene"
    assert first.shots[2].pattern == "big-number"
    assert first.shots[3].pattern == "layered-stack"
    assert first.throughline
    assert {item.section for item in first.sections} == {"问题", "解决"}


def test_plan_input_hash_changes_with_script_but_not_style():
    shots = [{"seq": 1, "narration": "第一句", "section": "问题"}]
    base = plan_input_hash(CONTEXT, shots, "deepseek-flash")
    assert base == plan_input_hash(CONTEXT, list(shots), "deepseek-flash")
    changed = plan_input_hash(
        CONTEXT, [{"seq": 1, "narration": "改过的第一句", "section": "问题"}], "deepseek-flash"
    )
    assert changed != base
    assert plan_input_hash(CONTEXT, shots, "other-model") != base


def test_generate_visual_plan_retries_validation_error():
    class RetryLLM:
        def __init__(self) -> None:
            self.users: list[str] = []

        async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
            self.users.append(user)
            if len(self.users) == 1:
                return {"throughline": "x", "shots": []}
            return _valid_plan_dict([1])

    llm = RetryLLM()
    plan = asyncio.run(
        generate_visual_plan(
            llm,
            context=CONTEXT,
            shot_infos=[{"seq": 1, "narration": "第一句", "section": "问题"}],
        )
    )
    assert plan.throughline == "请求穿过网关的旅程"
    assert len(llm.users) == 2
    assert "上一次规划失败" in llm.users[1]


def test_generate_visual_plan_raises_after_two_failures():
    class BadLLM:
        def __init__(self) -> None:
            self.calls = 0

        async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
            self.calls += 1
            return {"throughline": "", "shots": []}

    llm = BadLLM()
    with pytest.raises(VisualPlanError):
        asyncio.run(
            generate_visual_plan(
                llm,
                context=CONTEXT,
                shot_infos=[{"seq": 1, "narration": "第一句", "section": "问题"}],
            )
        )
    assert llm.calls == 2


def test_check_motifs_requires_markers():
    payload = {"shot_plan": {"motif_ids": ["core"]}}
    _check_motifs('<div data-motif="core" />', payload)
    with pytest.raises(RemotionPolicyError, match="core"):
        _check_motifs("<div />", payload)


def test_shot_payload_injects_plan_slices():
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
                narration="第一句",
                duration_ms=3000,
                lines=[
                    ShotLineSpec(
                        line_id="l1", seq=1, text="第一句", duration_ms=3000
                    )
                ],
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
        visual_plan={"throughline": "主线", "motifs": []},
        shot_plan={"seq": 1, "pattern": "pipeline"},
        section_plan={"section": "问题"},
        neighbors={"previous": None, "next": None},
    )
    assert payload["visual_plan"] == {"throughline": "主线", "motifs": []}
    assert payload["shot_plan"]["pattern"] == "pipeline"
    assert payload["section_plan"]["section"] == "问题"
    assert payload["neighbors"] == {"previous": None, "next": None}


def test_generate_one_rejects_missing_motif_marker():
    class MissingMotifLLM:
        async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
            return {
                "schema_version": "1",
                "component_name": "Shot_0001",
                "code": (
                    "import {Stage} from '../components/Stage';\n"
                    "export const Shot_0001 = () => <Stage><div /></Stage>;\n"
                ),
                "summary": "missing motif",
            }

    payload = {
        "component_name": "Shot_0001",
        "assets": [],
        "previous_tail": "",
        "shot_plan": {"seq": 1, "pattern": "pipeline", "motif_ids": ["core"]},
    }
    with pytest.raises(RemotionPolicyError, match="core"):
        asyncio.run(
            _generate_one(
                MissingMotifLLM(),
                context={"title": "t", "topic": "t", "summary": "", "outline": "[]"},
                payload=payload,
            )
        )


async def seed_two_shots(session, episode_id: str) -> None:
    session.add_all(
        [
            ScriptLine(
                episode_id=episode_id,
                seq=1,
                speaker="roxy",
                section="问题",
                text="请求先进入网关，然后依次分发到服务",
                char_count=18,
            ),
            ScriptLine(
                episode_id=episode_id,
                seq=2,
                speaker="roxy",
                section="解决",
                text="并发请求提升到 87%，延迟降低 3 倍",
                char_count=18,
            ),
        ]
    )
    await session.flush()
    lines = list(
        await session.scalars(
            select(ScriptLine)
            .where(ScriptLine.episode_id == episode_id)
            .order_by(ScriptLine.seq)
        )
    )
    session.add_all(
        [
            Shot(
                episode_id=episode_id,
                script_line_id=lines[0].id,
                seq=1,
                duration_ms=2000,
                card_type="pure_text",
                card_payload={"text": "网关"},
                character_image="character_packs/placeholder/character.png",
                character_position="left",
                bg="paper",
                continuity_group="g1",
            ),
            Shot(
                episode_id=episode_id,
                script_line_id=lines[1].id,
                seq=2,
                duration_ms=2000,
                card_type="pure_text",
                card_payload={"text": "87%"},
                bg="paper",
            ),
        ]
    )
    row = await session.get(Episode, episode_id)
    row.status = EpisodeStatus.READY
    await session.commit()


class PlanAwareLLM:
    def __init__(self) -> None:
        self.plan_calls = 0
        self.code_calls = 0
        self.code_prompts: list[str] = []

    async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
        if "制定全片视觉规划" in user:
            self.plan_calls += 1
            return _valid_plan_dict(
                [1, 2], patterns=["pipeline", "big-number"]
            )
        self.code_calls += 1
        self.code_prompts.append(user)
        name = re.findall(r'"component_name":\s*"(Shot_\d+)"', user)[-1]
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
  return (
    <Stage>
      <Character src="assets/character.png" side="left"
        offsetX={{(1 - enter) * -420}} opacity={{Math.min(1, enter * 1.5)}}
        scale={{0.94 + enter * 0.06}} rotate={{(1 - enter) * -2}} />
      <SafeContent characterSide="left">
        <div data-motif="core" style={{{{position: 'absolute', left: 0, top: 60, width: 800,
          color: t.ink, opacity: enter}}}}>
          <Headline size="subtitle">镜头 {name}</Headline>
        </div>
      </SafeContent>
    </Stage>
  );
}};
"""
        return {
            "schema_version": "1",
            "component_name": name,
            "code": code,
            "summary": f"planned shot {name}",
        }


async def test_codegen_uses_and_caches_visual_plan(
    episode, session, monkeypatch, tmp_path
):
    _, ep = episode
    await seed_two_shots(session, ep["id"])
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_visual_plan_enabled", True)
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    monkeypatch.setattr(settings, "remotion_work_root", str(tmp_path))
    llm = PlanAwareLLM()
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
    assert result["meta"]["enabled"] is True
    assert llm.plan_calls == 1
    assert llm.code_calls == 2
    assert result["meta"]["visual_plan_hash"]
    episode_row = await session.get(Episode, ep["id"])
    await session.refresh(episode_row)
    assert episode_row.visual_plan["throughline"] == "请求穿过网关的旅程"
    assert episode_row.visual_plan_hash == result["meta"]["visual_plan_hash"]
    joined = "\n".join(llm.code_prompts)
    assert "全片视觉规划" in joined
    assert '"throughline": "请求穿过网关的旅程"' in joined
    assert llm.code_prompts[0].count('"throughline"') == 1
    assert llm.code_prompts[0].count('"must_show"') == 1
    assert "流程管线" in joined
    assert "大数字" in joined
    assert "data-motif" in joined

    # 风格变化只改变镜头 payload，不应重算视觉规划。
    episode_row.style_ids = ["flat-vector"]
    node.status = NodeStatus.SUCCESS
    await session.commit()
    _, node2 = await start_remotion_codegen(session, ep["id"])
    await session.commit()
    result2 = await generate_remotion_code(session, ep["id"], node2.id)
    await session.commit()
    assert result2["failures"] == {}, result2["failures"]
    assert llm.plan_calls == 1
    assert llm.code_calls == 4
    assert '"id": "flat-vector"' in llm.code_prompts[-1]


async def test_codegen_uses_thinking_for_planner_but_not_regular_shots(
    episode, session, monkeypatch, tmp_path
):
    _, ep = episode
    await seed_two_shots(session, ep["id"])
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_visual_plan_enabled", True)
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    monkeypatch.setattr(settings, "remotion_work_root", str(tmp_path))
    monkeypatch.setattr(settings, "remotion_plan_thinking_enabled", True)
    monkeypatch.setattr(settings, "remotion_plan_reasoning_effort", "high")
    monkeypatch.setattr(settings, "remotion_plan_max_tokens", 24576)
    monkeypatch.setattr(settings, "remotion_thinking_enabled", False)
    monkeypatch.setattr(settings, "remotion_shot_max_tokens", 40960)
    monkeypatch.setattr(settings, "remotion_thinking_token_budget", 32768)

    class RecordingPlanLLM(PlanAwareLLM):
        def __init__(self) -> None:
            super().__init__()
            self.provider = "deepseek"
            self.plan_states: list[tuple[tuple[bool, str | None] | None, int]] = []
            self.code_states: list[tuple[tuple[bool, str | None] | None, int]] = []

        async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
            state = (current_thinking_override(), max_tokens)
            if "制定全片视觉规划" in user:
                self.plan_states.append(state)
            else:
                self.code_states.append(state)
            return await super().chat_json(
                system, user, temperature=temperature, max_tokens=max_tokens
            )

    llm = RecordingPlanLLM()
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
    assert llm.plan_states == [((True, "high"), 24576 + 32768)]
    assert llm.code_states == [((False, None), 40960), ((False, None), 40960)]


async def test_codegen_falls_back_when_planner_keeps_failing(
    episode, session, monkeypatch, tmp_path
):
    _, ep = episode
    await seed_two_shots(session, ep["id"])
    settings = get_settings()
    monkeypatch.setattr(settings, "remotion_visual_plan_enabled", True)
    monkeypatch.setattr(settings, "remotion_codegen_concurrency", 1)
    monkeypatch.setattr(settings, "remotion_work_root", str(tmp_path))

    class BadPlanGoodCodeLLM(PlanAwareLLM):
        async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
            if "制定全片视觉规划" in user:
                self.plan_calls += 1
                return {"throughline": "x", "shots": []}
            return await super().chat_json(
                system, user, temperature=temperature, max_tokens=max_tokens
            )

    llm = BadPlanGoodCodeLLM()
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
    assert result["meta"]["enabled"] is True
    assert llm.plan_calls == 2
    assert llm.code_calls == 2
    episode_row = await session.get(Episode, ep["id"])
    await session.refresh(episode_row)
    assert episode_row.visual_plan["throughline"].startswith(ep["title"])
    assert episode_row.visual_plan_hash == result["meta"]["visual_plan_hash"]


async def test_get_remotion_returns_visual_plan(client, episode, session):
    _, ep = episode
    episode_row = await session.get(Episode, ep["id"])
    episode_row.visual_plan = _valid_plan_dict([1])
    episode_row.visual_plan_hash = "hash"
    await session.commit()
    response = await client.get(f"/api/v1/episodes/{ep['id']}/remotion")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["visual_plan"]["throughline"] == "请求穿过网关的旅程"


def test_validate_plan_requires_layout_and_motion_beats():
    data = _valid_plan_dict([1])
    data["shots"][0]["layout"]["primary"] = ""
    with pytest.raises(VisualPlanError, match="layout.primary"):
        validate_visual_plan(data, [1])

    data = _valid_plan_dict([1])
    data["shots"][0]["layout"]["text_hierarchy"] = []
    with pytest.raises(VisualPlanError, match="text_hierarchy"):
        validate_visual_plan(data, [1])

    data = _valid_plan_dict([1])
    data["shots"][0]["motion_beats"] = [
        {"line": 1, "action": "   ", "transition": ""}
    ]
    with pytest.raises(VisualPlanError, match="motion_beats"):
        validate_visual_plan(data, [1])


def test_validate_plan_normalizes_motion_beats_by_line_count():
    data = _valid_plan_dict([1])
    data["shots"][0]["motion_beats"] = [
        {"line": 3, "action": "第三句：结论定格", "transition": "翻转"},
        {"line": 1, "action": "第一句：主体入场", "transition": ""},
        {"line": 1, "action": "重复的第一句", "transition": "冲入"},
        {"line": 2, "action": "第二句：展开细节", "transition": "上推"},
    ]
    plan = validate_visual_plan(data, [1], line_counts={1: 3})
    beats = plan.shots[0].motion_beats
    assert [beat.line for beat in beats] == [1, 2, 3]
    assert beats[0].action == "第一句：主体入场"
    assert beats[0].transition == "自然入场"
    assert beats[2].transition == "翻转"

    data = _valid_plan_dict([1])
    data["shots"][0]["motion_beats"] = [
        {"line": 1, "action": "只写了一句", "transition": ""}
    ]
    with pytest.raises(VisualPlanError, match="缺少第 2、3 句"):
        validate_visual_plan(data, [1], line_counts={1: 3})


def test_fallback_plan_includes_layout_and_motion_beats():
    shot_infos = [
        {
            "seq": 1,
            "section": "问题",
            "narration": "请求先进入网关，然后依次分发到各个服务",
            "has_character": True,
            "character_position": "left",
            "lines": [
                {"line_id": "l1", "seq": 1, "text": "请求先进入网关"},
                {"line_id": "l2", "seq": 2, "text": "然后依次分发到各个服务"},
                {"line_id": "l3", "seq": 3, "text": "最后由网关汇总结果"},
            ],
        }
    ]
    plan = fallback_visual_plan(CONTEXT, shot_infos)
    shot = plan.shots[0]
    assert shot.layout.primary
    assert "x=900..1760" in shot.layout.primary
    assert shot.layout.secondary
    assert shot.layout.annotation
    assert len(shot.layout.text_hierarchy) >= 2
    assert [beat.line for beat in shot.motion_beats] == [1, 2, 3]
    assert all(beat.action and beat.transition for beat in shot.motion_beats)
    assert len({beat.transition for beat in shot.motion_beats}) == 3
    assert "请求先进入网关" in shot.motion_beats[0].action


def test_generate_visual_plan_checks_all_lines_from_shot_infos():
    class LineAwareLLM:
        def __init__(self) -> None:
            self.users: list[str] = []

        async def chat_json(self, system, user, *, temperature=0.7, max_tokens=2000):
            self.users.append(user)
            data = _valid_plan_dict([1])
            if len(self.users) == 1:
                data["shots"][0]["motion_beats"] = [
                    {"line": 1, "action": "第一句入场", "transition": "冲入"}
                ]
            else:
                data["shots"][0]["motion_beats"] = [
                    {"line": 1, "action": "第一句入场", "transition": "冲入"},
                    {"line": 2, "action": "第二句展开", "transition": "翻转"},
                ]
            return data

    llm = LineAwareLLM()
    plan = asyncio.run(
        generate_visual_plan(
            llm,
            context=CONTEXT,
            shot_infos=[
                {
                    "seq": 1,
                    "section": "问题",
                    "narration": "第一句。第二句。",
                    "lines": [
                        {"line_id": "l1", "seq": 1, "text": "第一句。"},
                        {"line_id": "l2", "seq": 2, "text": "第二句。"},
                    ],
                }
            ],
        )
    )
    assert len(llm.users) == 2
    assert "缺少第 2 句" in llm.users[1]
    assert len(plan.shots[0].motion_beats) == 2
