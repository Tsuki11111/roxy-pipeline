"""Remotion 构图模式目录（与 prompts/remotion/patterns/*.md 一一对应）。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PatternSpec:
    id: str
    name: str
    summary: str
    best_for: str


PATTERNS: tuple[PatternSpec, ...] = (
    PatternSpec(
        id="metaphor-scene",
        name="隐喻场景",
        summary="用主体物件/角色小场景和辅助元素把抽象概念演出来。",
        best_for="开场、概念引入、角色演示、需要记忆点的解释",
    ),
    PatternSpec(
        id="comparison",
        name="对比对照",
        summary="左右两极 + 中缝关系标记，逐行/逐项对照并给结论。",
        best_for="A vs B、新旧方案、误区与正解、前后差异",
    ),
    PatternSpec(
        id="pipeline",
        name="流程管线",
        summary="3–6 个节点沿清晰路径排列，连线生长并逐个点亮。",
        best_for="输入输出、请求链路、工具调用、Agent 循环、步骤拆解",
    ),
    PatternSpec(
        id="layered-stack",
        name="分层堆栈",
        summary="3–6 层垂直堆叠或等轴层叠，自底向上搭建并高亮当前层。",
        best_for="系统架构、技术栈、依赖关系、冰山模型、抽象层级",
    ),
    PatternSpec(
        id="big-number",
        name="大数字",
        summary="巨大数字/单位配 2–3 个解释性图表，让统计有上下文。",
        best_for="百分比、倍数、成本、延迟、规模、反直觉数据",
    ),
    PatternSpec(
        id="timeline-journey",
        name="时间线旅程",
        summary="时间轴/路径上放 3–5 个里程碑，移动标记沿线推进。",
        best_for="历史演进、版本迭代、阶段流程、故事线",
    ),
    PatternSpec(
        id="anatomy-callout",
        name="解剖标注",
        summary="中心主体结构图 + 四周引出线标注部件，逐条点亮。",
        best_for="内部组成、部件拆解、技术原理、系统构成",
    ),
    PatternSpec(
        id="split-panel",
        name="分栏分屏",
        summary="2–4 个清晰分区并列展示要点，每区有图标、标题与图形。",
        best_for="并列原因、步骤清单、维度拆解、多面展示",
    ),
)

PATTERN_IDS: tuple[str, ...] = tuple(item.id for item in PATTERNS)
PATTERN_MAP: dict[str, PatternSpec] = {item.id: item for item in PATTERNS}


def list_patterns() -> list[PatternSpec]:
    return list(PATTERNS)


def get_pattern(pattern_id: str | None) -> PatternSpec | None:
    if not pattern_id:
        return None
    return PATTERN_MAP.get(pattern_id)


def pattern_catalog() -> list[dict[str, str]]:
    return [
        {
            "id": item.id,
            "name": item.name,
            "summary": item.summary,
            "best_for": item.best_for,
        }
        for item in PATTERNS
    ]
