"""全片视觉规划：一次 LLM 规划、校验、缓存哈希与确定性降级。"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.agents.remotion.patterns import (
    PATTERN_IDS,
    PATTERN_MAP,
    pattern_catalog,
)
from app.agents.remotion.prompts import (
    load_plan_prompt,
    load_plan_system_prompt,
    patterns_hash,
    plan_prompt_hash,
)

PLAN_VERSION = 1
TEXT_POLICIES = {"none", "short", "full"}
COLOR_ROLES = {"accent", "accent2", "accent3", "ink", "inkSoft"}


class VisualPlanError(RuntimeError):
    pass


class MotifPlan(BaseModel):
    id: str = ""
    name: str = ""
    appearance: str = ""
    color_role: str = "accent"


class SectionPlan(BaseModel):
    section: str = ""
    key_visual: str = ""
    motif_ids: list[str] = Field(default_factory=list)


class LayoutPlan(BaseModel):
    primary: str = ""
    secondary: str = ""
    annotation: str = ""
    text_hierarchy: list[str] = Field(default_factory=list)


class MotionBeat(BaseModel):
    line: int = 1
    action: str = ""
    transition: str = ""


class ShotPlan(BaseModel):
    seq: int = 0
    role: str = ""
    pattern: str = ""
    visual_concept: str = ""
    must_show: list[str] = Field(default_factory=list)
    motif_ids: list[str] = Field(default_factory=list)
    text_policy: str = "short"
    layout: LayoutPlan = Field(default_factory=LayoutPlan)
    motion_beats: list[MotionBeat] = Field(default_factory=list)


class VisualPlan(BaseModel):
    version: int = PLAN_VERSION
    throughline: str = ""
    motifs: list[MotifPlan] = Field(default_factory=list)
    sections: list[SectionPlan] = Field(default_factory=list)
    shots: list[ShotPlan] = Field(default_factory=list)


def _clean_text(value: object, limit: int) -> str:
    if value is None:
        return ""
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text[:limit]


def _clean_list(
    value: object, *, max_items: int, max_len: int
) -> list[str]:
    if not isinstance(value, (list, tuple)):
        return []
    result: list[str] = []
    for item in value:
        text = _clean_text(item, max_len)
        if text and text not in result:
            result.append(text)
        if len(result) >= max_items:
            break
    return result


def _next_pattern(pattern: str) -> str:
    if pattern not in PATTERN_IDS:
        return PATTERN_IDS[0]
    start = PATTERN_IDS.index(pattern)
    for offset in range(1, len(PATTERN_IDS)):
        candidate = PATTERN_IDS[(start + offset) % len(PATTERN_IDS)]
        if candidate != pattern:
            return candidate
    return PATTERN_IDS[0]


def _ensure_pattern_variety(shots: list[ShotPlan]) -> list[ShotPlan]:
    result: list[ShotPlan] = []
    for shot in shots:
        pattern = shot.pattern
        if (
            len(result) >= 2
            and pattern == result[-1].pattern
            and pattern == result[-2].pattern
        ):
            pattern = _next_pattern(pattern)
            shot = shot.model_copy(update={"pattern": pattern})
        result.append(shot)
    return result


def validate_visual_plan(
    data: dict | VisualPlan,
    expected_seqs: list[int],
    *,
    line_counts: dict[int, int] | None = None,
) -> VisualPlan:
    expected = sorted(set(int(seq) for seq in expected_seqs))
    if not expected:
        raise VisualPlanError("没有可规划的镜头")
    try:
        if isinstance(data, VisualPlan):
            raw = data.model_dump()
        elif isinstance(data, dict):
            raw = data
        else:
            raise VisualPlanError("视觉规划必须是 JSON 对象")
        plan = VisualPlan.model_validate(raw)
    except ValidationError as exc:
        details = []
        for error in exc.errors()[:8]:
            location = ".".join(str(part) for part in error.get("loc", ())) or "plan"
            details.append(f"{location}: {error.get('msg')}")
        raise VisualPlanError("规划 JSON 结构不合法：" + "; ".join(details)) from exc

    throughline = _clean_text(plan.throughline, 500)
    if not throughline:
        raise VisualPlanError("throughline 不能为空")

    motifs: list[MotifPlan] = []
    motif_ids: set[str] = set()
    for motif in plan.motifs[:8]:
        motif_id = _clean_text(motif.id, 48)
        name = _clean_text(motif.name, 80)
        appearance = _clean_text(motif.appearance, 300)
        if not motif_id:
            raise VisualPlanError("motifs 中存在空 id")
        if motif_id in motif_ids:
            raise VisualPlanError(f"母题 id 重复：{motif_id}")
        if not name or not appearance:
            raise VisualPlanError(f"母题 {motif_id} 缺少 name 或 appearance")
        color_role = _clean_text(motif.color_role, 24) or "accent"
        if color_role not in COLOR_ROLES:
            color_role = "accent"
        motifs.append(
            MotifPlan(
                id=motif_id,
                name=name,
                appearance=appearance,
                color_role=color_role,
            )
        )
        motif_ids.add(motif_id)

    sections: list[SectionPlan] = []
    seen_sections: set[str] = set()
    for section in plan.sections:
        section_name = _clean_text(section.section, 100)
        if not section_name or section_name in seen_sections:
            continue
        section_motifs = _clean_list(
            section.motif_ids, max_items=6, max_len=48
        )
        unknown = [mid for mid in section_motifs if mid not in motif_ids]
        if unknown:
            raise VisualPlanError(
                f"章节「{section_name}」引用了未定义母题：{', '.join(unknown)}"
            )
        sections.append(
            SectionPlan(
                section=section_name,
                key_visual=_clean_text(section.key_visual, 200),
                motif_ids=section_motifs,
            )
        )
        seen_sections.add(section_name)

    entry_seqs = [int(shot.seq) for shot in plan.shots]
    if len(entry_seqs) != len(set(entry_seqs)):
        raise VisualPlanError("shots 中 seq 重复")
    missing = sorted(set(expected) - set(entry_seqs))
    extra = sorted(set(entry_seqs) - set(expected))
    if missing or extra:
        parts: list[str] = []
        if missing:
            parts.append(f"缺少镜头 {missing}")
        if extra:
            parts.append(f"多出未知镜头 {extra}")
        raise VisualPlanError("；".join(parts))

    shots: list[ShotPlan] = []
    for shot in sorted(plan.shots, key=lambda item: int(item.seq)):
        seq = int(shot.seq)
        pattern = _clean_text(shot.pattern, 60)
        if pattern not in PATTERN_MAP:
            raise VisualPlanError(
                f"镜头 {seq} 使用了未知构图模式「{pattern}」，"
                f"可选：{', '.join(PATTERN_IDS)}"
            )
        visual_concept = _clean_text(shot.visual_concept, 300)
        if not visual_concept:
            raise VisualPlanError(f"镜头 {seq} 缺少 visual_concept")
        shot_motifs = _clean_list(shot.motif_ids, max_items=6, max_len=48)
        unknown = [mid for mid in shot_motifs if mid not in motif_ids]
        if unknown:
            raise VisualPlanError(
                f"镜头 {seq} 引用了未定义母题：{', '.join(unknown)}"
            )
        text_policy = (_clean_text(shot.text_policy, 20) or "short").lower()
        if text_policy not in TEXT_POLICIES:
            text_policy = "short"
        layout_raw = shot.layout if isinstance(shot.layout, LayoutPlan) else LayoutPlan()
        layout_primary = _clean_text(layout_raw.primary, 300)
        if not layout_primary:
            raise VisualPlanError(
                f"镜头 {seq} 缺少 layout.primary：请写清主区位置（1920×1080 坐标范围）和主体构图"
            )
        text_hierarchy = _clean_list(
            layout_raw.text_hierarchy, max_items=4, max_len=80
        )
        if not text_hierarchy:
            raise VisualPlanError(
                f"镜头 {seq} 缺少 layout.text_hierarchy：请列出 2–3 级文字层级"
                "（如 主标题 84px / 关键句 34px / 标签 24px；无画面文字写「无画面文字」）"
            )
        layout = LayoutPlan(
            primary=layout_primary,
            secondary=_clean_text(layout_raw.secondary, 240),
            annotation=_clean_text(layout_raw.annotation, 240),
            text_hierarchy=text_hierarchy,
        )
        raw_beats = shot.motion_beats if isinstance(shot.motion_beats, list) else []
        cleaned_beats: list[MotionBeat] = []
        for beat in raw_beats[:8]:
            if not isinstance(beat, (MotionBeat, dict)):
                continue
            line_no = int(getattr(beat, "line", 1) if isinstance(beat, MotionBeat) else beat.get("line", 1) or 1)
            action = _clean_text(
                getattr(beat, "action", "") if isinstance(beat, MotionBeat) else beat.get("action"),
                200,
            )
            if not action:
                continue
            transition = _clean_text(
                getattr(beat, "transition", "") if isinstance(beat, MotionBeat) else beat.get("transition"),
                80,
            ) or "自然入场"
            cleaned_beats.append(
                MotionBeat(line=max(1, line_no), action=action, transition=transition)
            )
        if not cleaned_beats:
            raise VisualPlanError(
                f"镜头 {seq} 缺少 motion_beats：请按台词逐句写清动画节拍（action + transition）"
            )
        line_count = None
        if line_counts and seq in line_counts:
            line_count = max(1, int(line_counts[seq]))
        if line_count is not None:
            by_line: dict[int, MotionBeat] = {}
            for beat in cleaned_beats:
                clamped = min(line_count, max(1, beat.line))
                if clamped not in by_line:
                    by_line[clamped] = MotionBeat(
                        line=clamped,
                        action=beat.action,
                        transition=beat.transition,
                    )
            missing_lines = [
                number for number in range(1, line_count + 1) if number not in by_line
            ]
            if missing_lines:
                raise VisualPlanError(
                    f"镜头 {seq} 有 {line_count} 句台词，motion_beats 缺少第 "
                    + "、".join(str(number) for number in missing_lines)
                    + " 句的节拍"
                )
            motion_beats = [by_line[number] for number in range(1, line_count + 1)]
        else:
            deduped: dict[int, MotionBeat] = {}
            for beat in cleaned_beats:
                deduped.setdefault(beat.line, beat)
            motion_beats = [deduped[number] for number in sorted(deduped)]
        shots.append(
            ShotPlan(
                seq=seq,
                role=_clean_text(shot.role, 60) or "讲解",
                pattern=pattern,
                visual_concept=visual_concept,
                must_show=_clean_list(shot.must_show, max_items=5, max_len=80),
                motif_ids=shot_motifs,
                text_policy=text_policy,
                layout=layout,
                motion_beats=motion_beats,
            )
        )

    return VisualPlan(
        version=PLAN_VERSION,
        throughline=throughline,
        motifs=motifs,
        sections=sections,
        shots=_ensure_pattern_variety(shots),
    )


def _parse_plan_data(raw: object) -> dict:
    if isinstance(raw, dict):
        return raw
    if not isinstance(raw, str):
        raise VisualPlanError("规划输出不是 JSON 对象")
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    candidate = text[start : end + 1] if start >= 0 and end > start else text
    try:
        value = json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise VisualPlanError(f"规划输出不是合法 JSON：{exc.msg}") from exc
    if not isinstance(value, dict):
        raise VisualPlanError("规划输出不是 JSON 对象")
    return value


async def generate_visual_plan(
    llm,
    *,
    context: dict[str, Any],
    shot_infos: list[dict[str, Any]],
    max_tokens: int = 12000,
    temperature: float = 0.35,
) -> VisualPlan:
    ordered = sorted(shot_infos, key=lambda item: int(item.get("seq", 0)))
    expected_seqs = [int(item["seq"]) for item in ordered]
    shots_json = json.dumps(ordered, ensure_ascii=False, indent=2)
    patterns_json = json.dumps(pattern_catalog(), ensure_ascii=False, indent=2)
    feedback = "无"
    last_error = ""
    line_counts: dict[int, int] = {}
    for info in ordered:
        seq = int(info.get("seq", 0))
        lines = info.get("lines")
        if isinstance(lines, list) and lines:
            line_counts[seq] = len(lines)
        elif int(info.get("line_count") or 0) > 0:
            line_counts[seq] = int(info.get("line_count") or 1)
    for _attempt in range(2):
        prompt = load_plan_prompt(
            title=context.get("title") or "",
            topic=context.get("topic") or "",
            summary=context.get("summary") or "",
            outline=context.get("outline") or "[]",
            shots_json=shots_json,
            patterns_json=patterns_json,
            shot_count=len(expected_seqs),
            error_feedback=feedback,
        )
        try:
            raw = await llm.chat_json(
                load_plan_system_prompt(),
                prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return validate_visual_plan(
                _parse_plan_data(raw), expected_seqs, line_counts=line_counts
            )
        except Exception as exc:
            last_error = str(exc).strip() or exc.__class__.__name__
            feedback = f"{last_error[:800]} — 请修正后重新输出完整 JSON。"
    raise VisualPlanError(last_error or "视觉规划失败")


def build_plan_inputs(
    context: dict[str, Any], shot_infos: list[dict[str, Any]]
) -> dict[str, Any]:
    ordered = sorted(shot_infos, key=lambda item: int(item.get("seq", 0)))
    return {
        "version": PLAN_VERSION,
        "plan_prompt_hash": plan_prompt_hash(),
        "patterns_hash": patterns_hash(),
        "episode": {
            "title": str(context.get("title") or ""),
            "topic": str(context.get("topic") or ""),
            "summary": str(context.get("summary") or ""),
            "outline": str(context.get("outline") or "[]"),
        },
        "shots": ordered,
    }


def plan_input_hash(
    context: dict[str, Any],
    shot_infos: list[dict[str, Any]],
    model: str | None,
) -> str:
    payload = {
        "inputs": build_plan_inputs(context, shot_infos),
        "model": model or "",
    }
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, default=str
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _guess_pattern(text: str) -> str:
    lower = (text or "").lower()
    if any(
        keyword in lower
        for keyword in ("对比", "相比", "区别", "差异", "而不是", "前后", "vs")
    ):
        return "comparison"
    if any(
        keyword in lower
        for keyword in (
            "输入",
            "输出",
            "流程",
            "步骤",
            "链路",
            "管线",
            "调用",
            "请求",
            "响应",
            "首先",
            "然后",
            "最后",
            "依次",
        )
    ):
        return "pipeline"
    if any(
        keyword in lower
        for keyword in (
            "架构",
            "分层",
            "底层",
            "上层",
            "堆栈",
            "依赖",
            "基础之上",
            "自下而上",
            "冰山",
        )
    ):
        return "layered-stack"
    if re.search(
        r"\d+(?:\.\d+)?\s*(?:%|％|倍|亿|万|秒|毫秒|ms|次|个|token)",
        lower,
    ) or any(
        keyword in lower
        for keyword in ("数字", "统计", "指标", "占比", "成本", "延迟")
    ):
        return "big-number"
    if any(
        keyword in lower
        for keyword in (
            "历史",
            "年代",
            "时代",
            "阶段",
            "演进",
            "演变",
            "发展",
            "时间线",
            "里程碑",
            "旅程",
        )
    ):
        return "timeline-journey"
    if any(
        keyword in lower
        for keyword in ("组成", "构成", "部件", "内部", "拆解", "结构", "包括")
    ):
        return "anatomy-callout"
    if any(
        keyword in lower
        for keyword in ("并列", "三方面", "三类", "多个方面", "维度", "清单", "分别")
    ):
        return "split-panel"
    return "metaphor-scene"


_PATTERN_LAYOUT_HINTS: dict[str, tuple[str, str, str]] = {
    "metaphor-scene": (
        "主体装置/场景核心（占内容区约 55%，带明确轮廓与 2–4 个部件）",
        "辅助道具、因果箭头与状态元素，围绕主体错峰出现",
        "短标题/图例/注释与指示线",
    ),
    "comparison": (
        "左栏：3–5 个对应维度逐行排列（图标+标签/数值）",
        "右栏：与左栏同高对齐的对应维度",
        "中缝 VS/箭头/天平时钟与顶部两栏标题",
    ),
    "pipeline": (
        "3–5 个流程节点沿清晰路径排列（图标+标签+状态点）",
        "节点间连接线/箭头与沿路径移动的数据点",
        "顶部标题与底部结论注释",
    ),
    "layered-stack": (
        "3–6 层堆栈自下而上排列（图标+层名+关键内容）",
        "侧边层说明/层间支撑箭头与高亮层扫光",
        "层名标签与顶部/底部结论注释",
    ),
    "big-number": (
        "巨大主数字+单位（占主区中心，字号 hero/display）",
        "3 根对比柱/进度环/数据阵列等解释性图形",
        "语境注释（对应台词事实）与单位小标签",
    ),
    "timeline-journey": (
        "横向或纵向时间轴+3–5 个里程碑节点（图标+年份/阶段）",
        "沿轴推进的移动标记与进度高亮线",
        "节点关键词与阶段说明",
    ),
    "anatomy-callout": (
        "中心主体结构图（3–8 个可辨认部件，非单个圆形）",
        "3–5 条引出线/Connector 与高亮部件",
        "每条标注的短标签+一行说明",
    ),
    "split-panel": (
        "2–4 个清晰分栏中的主区（图标+标题+迷你图形）",
        "其余并列分栏，与主区共享网格和基线",
        "分栏标题、短说明与分隔线/材质区隔",
    ),
}
_FALLBACK_TRANSITIONS = (
    "横向冲入 + 缩放冲击",
    "揭示（clipPath 擦除）+ 轻微上浮",
    "翻转（rotateY）+ 上推切换",
    "缩放冲击 + 强调色高亮",
)


def _fallback_layout(pattern: str, character_position: str | None) -> LayoutPlan:
    if character_position == "left":
        zone = "可用内容区 x=900..1760, y=130..900（角色在左，左侧 x<840 留给角色）"
    elif character_position == "right":
        zone = "可用内容区 x=160..1020, y=130..900（角色在右，右侧留给角色）"
    elif character_position == "center":
        zone = "可用内容区 x=60..560 或 x=1340..1840, y=130..900（角色居中，中间留给角色）"
    else:
        zone = "全幅内容区 x=120..1800, y=130..900（无角色）"
    primary, secondary, annotation = _PATTERN_LAYOUT_HINTS.get(
        pattern, _PATTERN_LAYOUT_HINTS["metaphor-scene"]
    )
    return LayoutPlan(
        primary=f"{zone}；主区：{primary}",
        secondary=f"次区：{secondary}",
        annotation=f"注释区：{annotation}",
        text_hierarchy=["主标题 84px（title）", "关键句 34px（body）", "标注/标签 24px（caption）"],
    )


def _fallback_beats(
    info: dict[str, Any], line_count: int
) -> list[MotionBeat]:
    lines = info.get("lines") if isinstance(info.get("lines"), list) else []
    narration = _clean_text(info.get("narration"), 160)
    beats: list[MotionBeat] = []
    for number in range(1, max(1, line_count) + 1):
        text = ""
        if number - 1 < len(lines):
            item = lines[number - 1]
            if isinstance(item, dict):
                text = _clean_text(item.get("text"), 80)
        if not text:
            text = narration
        snippet = text[:36] or "本句内容"
        if number == 1:
            action = f"第1句入场：建立主体并呈现「{snippet}」对应的核心图形"
        else:
            action = f"第{number}句推进：切换/叠加「{snippet}」对应的图形与关键文字"
        beats.append(
            MotionBeat(
                line=number,
                action=action,
                transition=_FALLBACK_TRANSITIONS[(number - 1) % len(_FALLBACK_TRANSITIONS)],
            )
        )
    return beats


def fallback_visual_plan(
    context: dict[str, Any], shot_infos: list[dict[str, Any]]
) -> VisualPlan:
    ordered = sorted(shot_infos, key=lambda item: int(item.get("seq", 0)))
    sections_by_name: dict[str, SectionPlan] = {}
    shots: list[ShotPlan] = []
    for index, info in enumerate(ordered):
        seq = int(info.get("seq") or index + 1)
        section = _clean_text(info.get("section"), 100)
        card = info.get("card") if isinstance(info.get("card"), dict) else {}
        text = " ".join(
            part
            for part in (
                _clean_text(info.get("narration"), 600),
                _clean_text(card.get("text"), 200),
            )
            if part
        )
        pattern = _guess_pattern(text)
        if len(shots) >= 2 and pattern == shots[-1].pattern == shots[-2].pattern:
            pattern = _next_pattern(pattern)
        if index == 0:
            role = "开场"
        elif index == len(ordered) - 1 and len(ordered) > 1:
            role = "收束"
        else:
            role = section or "讲解"
        lines = info.get("lines") if isinstance(info.get("lines"), list) else []
        if lines:
            line_count = len(lines)
        else:
            line_count = max(1, int(info.get("line_count") or 1))
        shots.append(
            ShotPlan(
                seq=seq,
                role=role[:60],
                pattern=pattern,
                visual_concept=_clean_text(text, 140) or "用图形演示本句含义",
                must_show=[],
                motif_ids=[],
                text_policy="short",
                layout=_fallback_layout(pattern, info.get("character_position")),
                motion_beats=_fallback_beats(info, line_count),
            )
        )
        if section and section not in sections_by_name:
            sections_by_name[section] = SectionPlan(
                section=section,
                key_visual=_clean_text(text, 160),
                motif_ids=[],
            )
    title = _clean_text(context.get("title"), 120)
    summary = _clean_text(
        context.get("summary") or context.get("topic"), 220
    )
    if title and summary:
        throughline = f"{title}：{summary}"[:400]
    else:
        throughline = title or summary or "围绕主题展开连续视觉讲解"
    return VisualPlan(
        version=PLAN_VERSION,
        throughline=throughline,
        motifs=[],
        sections=list(sections_by_name.values()),
        shots=_ensure_pattern_variety(shots),
    )


def plan_global_context(plan: VisualPlan) -> dict[str, Any]:
    return {
        "throughline": plan.throughline,
        "motifs": [motif.model_dump() for motif in plan.motifs],
    }


def plan_shot_context(plan: VisualPlan | None, seq: int) -> dict[str, Any] | None:
    if plan is None:
        return None
    for shot in plan.shots:
        if shot.seq == seq:
            return shot.model_dump()
    return None


def plan_section_context(
    plan: VisualPlan | None, section: str
) -> dict[str, Any] | None:
    if plan is None or not section:
        return None
    for item in plan.sections:
        if item.section == section:
            return item.model_dump()
    return None


def plan_neighbors(plan: VisualPlan | None, seq: int) -> dict[str, Any] | None:
    if plan is None:
        return None
    ordered = sorted(plan.shots, key=lambda item: item.seq)
    index = next((i for i, item in enumerate(ordered) if item.seq == seq), -1)
    if index < 0:
        return None

    def brief(item: ShotPlan) -> dict[str, Any]:
        return {
            "seq": item.seq,
            "role": item.role,
            "pattern": item.pattern,
            "visual_concept": item.visual_concept[:140],
            "layout_primary": item.layout.primary[:100],
        }

    return {
        "previous": brief(ordered[index - 1]) if index > 0 else None,
        "next": brief(ordered[index + 1]) if index < len(ordered) - 1 else None,
    }
