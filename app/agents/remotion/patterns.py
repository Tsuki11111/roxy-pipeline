"""Remotion 构图模式目录（与 prompts/remotion/patterns/*.md 一一对应）。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PatternSpec:
    id: str
    name: str
    summary: str
    best_for: str
    layout_skeleton: str = ""


PATTERNS: tuple[PatternSpec, ...] = (
    PatternSpec(
        id="metaphor-scene",
        name="隐喻场景",
        summary="用主体物件/角色小场景和辅助元素把抽象概念演出来。",
        best_for="开场、概念引入、角色演示、需要记忆点的解释",
        layout_skeleton="无角色: 主体 x=200..1060,y=170..780 + 右侧/下方短文字 x=1120..1780,y=240..820；有角色(左): 主体 x=900..1460,y=160..650 + 辅助元素 x=1480..1760,y=240..620 + 注释 x=900..1760,y=680..900；角色在右镜像。",
    ),
    PatternSpec(
        id="comparison",
        name="对比对照",
        summary="左右两极 + 中缝关系标记，逐行/逐项对照并给结论。",
        best_for="A vs B、新旧方案、误区与正解、前后差异",
        layout_skeleton="无角色: 左栏 x=110..880,y=280..860 + 右栏 x=1040..1810,y=280..860 + 中缝 x=900..1020 放 VS/箭头；有角色(左): 双栏缩到 x=900..1320 与 x=1420..1800 或上下对照，标题 y=140..240；角色在右镜像。",
    ),
    PatternSpec(
        id="pipeline",
        name="流程管线",
        summary="3–6 个节点沿清晰路径排列，连线生长并逐个点亮。",
        best_for="输入输出、请求链路、工具调用、Agent 循环、步骤拆解",
        layout_skeleton="无角色: 主链 x=140..1780,y=350..700，3–5 节点(宽约 240–300, 间距 80–110)，标题 y=120..250，结论 y=770..890；有角色(左): 主链 x=900..1760（3–4 节点或纵向链 y=180..860），角色在右镜像。",
    ),
    PatternSpec(
        id="layered-stack",
        name="分层堆栈",
        summary="3–6 层垂直堆叠或等轴层叠，自底向上搭建并高亮当前层。",
        best_for="系统架构、技术栈、依赖关系、冰山模型、抽象层级",
        layout_skeleton="无角色: 堆栈 x=200..1160，每层宽 860–960、高 100–130、间距 20，右侧说明 x=1240..1800；有角色(左): 堆栈 x=920..1740、层宽 720–800，说明嵌入层内或放层下；角色在右镜像。",
    ),
    PatternSpec(
        id="big-number",
        name="大数字",
        summary="巨大数字/单位配 2–3 个解释性图表，让统计有上下文。",
        best_for="百分比、倍数、成本、延迟、规模、反直觉数据",
        layout_skeleton="无角色: 巨数字 x=140..960,y=200..620（字号 216/132px），解释图 x=1080..1780,y=200..850（柱/环/阵列），语境注释在数字下方 y=650..880；有角色(左): 数字 x=900..1400，解释图 x=1440..1780 或竖排在 y=560..860；角色在右镜像。",
    ),
    PatternSpec(
        id="timeline-journey",
        name="时间线旅程",
        summary="时间轴/路径上放 3–5 个里程碑，移动标记沿线推进。",
        best_for="历史演进、版本迭代、阶段流程、故事线",
        layout_skeleton="无角色: 横轴 x=140..1780,y=520..580，3–5 里程碑交替放上方 y=170..460 / 下方 y=630..890；有角色(左): 横轴 x=900..1760 或改纵轴 x=1080,y=160..880，节点与说明在 x=900..1760；角色在右镜像。",
    ),
    PatternSpec(
        id="anatomy-callout",
        name="解剖标注",
        summary="中心主体结构图 + 四周引出线标注部件，逐条点亮。",
        best_for="内部组成、部件拆解、技术原理、系统构成",
        layout_skeleton="无角色: 主体结构图 x=600..1320,y=200..800 + 左侧标注 x=80..520 与右侧标注 x=1400..1840（各 2–3 条）；有角色(左): 主体 x=1000..1480,y=220..760 + 标注 x=1500..1840 或主体下方 y=760..900；角色在右镜像。",
    ),
    PatternSpec(
        id="split-panel",
        name="分栏分屏",
        summary="2–4 个清晰分区并列展示要点，每区有图标、标题与图形。",
        best_for="并列原因、步骤清单、维度拆解、多面展示",
        layout_skeleton="无角色: 1 大 + 2 小（大区 x=100..900,y=150..880；右上 x=980..1820,y=150..500；右下 x=980..1820,y=540..890）或 3 等宽列 x=100..620/700..1220/1300..1820,y=180..860；有角色(左): 右区两列 x=900..1320 与 x=1420..1800,y=170..860；角色在右镜像。",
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
            "layout_skeleton": item.layout_skeleton,
        }
        for item in PATTERNS
    ]
