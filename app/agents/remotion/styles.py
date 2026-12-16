"""Remotion 视频风格注册表（15 种 MG 动态设计风格 + 默认 Claude 暖纸）。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping


@dataclass(frozen=True)
class StyleSpec:
    id: str
    name: str
    name_en: str
    tagline: str
    description: str
    palette: list[str]
    highlights: list[str]
    preview: str | None = None
    public: bool = True


DEFAULT_STYLE_ID = "claude-paper"

DEFAULT_STYLE = StyleSpec(
    id=DEFAULT_STYLE_ID,
    name="Claude 暖纸",
    name_en="Claude Paper",
    tagline="暖纸墨字、陶土点缀的手写笔记感",
    description="项目原有默认风格：暖纸底、墨字、陶土与鼠尾草点缀，PaperCard 纸卡。",
    palette=["#f3eee3", "#23201b", "#bf5b3b", "#77856f"],
    highlights=["暖纸底", "纸卡", "手写星"],
    preview="/styles/claude-paper.svg",
    public=True,
)

STYLES: tuple[StyleSpec, ...] = (
    StyleSpec(
        id="flat-vector",
        name="扁平矢量",
        name_en="Flat Vector",
        tagline="高饱和纯色几何、弹性入退场的现代 MG 解释视频",
        description="纯色大色块与几何化图形，无渐变；弹性 overshoot、错峰入场和色块擦除转场。",
        palette=["#FFF6E9", "#2B2BFF", "#FF5A4E", "#FFC62B", "#2EE6A8"],
        highlights=["纯色几何", "弹性动效", "色块转场"],
        preview="/styles/flat-vector.webp",
    ),
    StyleSpec(
        id="line-art",
        name="线条动画",
        name_en="Line Art",
        tagline="深色底上一笔连成的香槟金细线，极简高级",
        description="以单色细线为唯一造型语言，stroke 描边生长、线转面与虚拟镜头跟随。",
        palette=["#0B1320", "#E9D7A5", "#F4EFE2"],
        highlights=["描边生长", "一笔画", "大留白"],
        preview="/styles/line-art.webp",
    ),
    StyleSpec(
        id="isometric",
        name="等轴 2.5D",
        name_en="Isometric 2.5D",
        tagline="粉彩微缩世界，30° 等轴视角搭建生长",
        description="无透视灭点的等轴投影，微缩场景、楼房生长动画与平行滑轨式运镜。",
        palette=["#CFC7F2", "#B8E6CF", "#FFD3B0", "#BFDDF5", "#33314D"],
        highlights=["30° 等轴", "微缩场景", "视差平移"],
        preview="/styles/isometric.webp",
    ),
    StyleSpec(
        id="3d-render",
        name="3D 渲染质感",
        name_en="3D Render",
        tagline="糖果色软胶、浅景深与柔和棚拍布光",
        description="用渐变与高光模拟 C4D/Blender 的 PBR 软胶质感，克隆阵列与长尾缓动。",
        palette=["#FFB7D5", "#FFF3E6", "#B8D8FF", "#D8C8FF", "#2A2238"],
        highlights=["软胶高光", "棚拍阴影", "长尾缓动"],
        preview="/styles/3d-render.webp",
    ),
    StyleSpec(
        id="cel-boil",
        name="逐帧手绘·线条沸腾",
        name_en="Cel & Line Boil",
        tagline="纸纹手绘线条每个 2 帧轻微呼吸",
        description="line boil 线条抖动、12fps 阶梯节奏、smear 拖影与手绘装饰，手作温度。",
        palette=["#F4ECD8", "#1E1A16", "#E6533C", "#F2C14E", "#3C7A89"],
        highlights=["Line Boil", "12fps 阶梯", "纸纹手绘"],
        preview="/styles/cel-boil.webp",
    ),
    StyleSpec(
        id="collage",
        name="拼贴剪贴",
        name_en="Collage",
        tagline="旧报纸、白边剪影与半调网点的复古拼贴",
        description="照片剪影白描边、半调网点、比例失衡的超现实拼装与定格式抽帧运动。",
        palette=["#E8DEC8", "#1B1815", "#F7F2E7", "#C8412D", "#2C4C7E", "#D9A441"],
        highlights=["白边剪影", "半调网点", "定格抽帧"],
        preview="/styles/collage.webp",
    ),
    StyleSpec(
        id="liquid",
        name="液态流动",
        name_en="Liquid Motion",
        tagline="有机曲线、拉丝滴落与波浪转场",
        description="metaball 融合感、波浪边缘转场、拉丝断裂回弹与次级液滴跟随。",
        palette=["#07142F", "#102A66", "#22D3EE", "#3B82F6", "#F472B6", "#E0F2FE"],
        highlights=["有机曲线", "波浪转场", "拉丝滴落"],
        preview="/styles/liquid.webp",
    ),
    StyleSpec(
        id="morph",
        name="形变动画",
        name_en="Shape Morph",
        tagline="一个图形丝滑连续地变成另一个图形",
        description="路径顶点插值、中介形状桥接、形变伴随位移旋转与挤压拉伸。",
        palette=["#F4F1EA", "#FF6B4A", "#2F6BFF", "#FFC93C", "#3BB273", "#181A2A"],
        highlights=["路径插值", "中介形状", "挤压拉伸"],
        preview="/styles/morph.webp",
    ),
    StyleSpec(
        id="bauhaus",
        name="几何包豪斯",
        name_en="Bauhaus",
        tagline="三原色与严格网格上的机械理性秩序",
        description="基础几何形、红黄蓝限定色、严格网格对齐与节拍驱动的模块化运动。",
        palette=["#F1E9DA", "#E03C31", "#F2B705", "#1E4FA3", "#111111"],
        highlights=["严格网格", "三原色", "节拍驱动"],
        preview="/styles/bauhaus.webp",
    ),
    StyleSpec(
        id="synthwave",
        name="复古合成波",
        name_en="Synthwave / VHS",
        tagline="霓虹透视网格、条纹日落与 VHS 扫描线",
        description="80s 霓虹辉光、透视网格滚动、日落渐变球、镀铬字与扫描线做旧链。",
        palette=["#15002E", "#FF2BD6", "#00E5FF", "#FF7A3D", "#FFE45C", "#D8E4FF"],
        highlights=["霓虹辉光", "透视网格", "VHS 扫描线"],
        preview="/styles/synthwave.webp",
    ),
    StyleSpec(
        id="aurora-glass",
        name="极光玻璃拟态",
        name_en="Aurora & Glass",
        tagline="弥散渐变极光与磨砂玻璃卡片的慢呼吸",
        description="大色斑高斯模糊漂移、玻璃卡片 1px 高光描边、邻近色低对比与缓慢节奏。",
        palette=["#0A0E1A", "#7C6CFF", "#4CC9F0", "#FF6EC7", "#2DD4BF", "#F5F8FF"],
        highlights=["极光色斑", "磨砂玻璃", "慢呼吸"],
        preview="/styles/aurora-glass.webp",
    ),
    StyleSpec(
        id="variety-captions",
        name="综艺花字",
        name_en="Variety Captions",
        tagline="高饱和撞色、粗描边与弹性 pop 的综艺包装",
        description="粗描边亮色字形、弹性 pop 入场、手绘爆炸框/汗滴/闪光等情绪化装饰。",
        palette=["#FFE14D", "#FF4D8D", "#35D0FF", "#FF8A3D", "#FFFFFF", "#151515"],
        highlights=["弹性 pop", "撞色描边", "星爆装饰"],
        preview="/styles/variety-captions.webp",
    ),
    StyleSpec(
        id="sticker-explainer",
        name="粗描边贴纸科普",
        name_en="Sticker Explainer",
        tagline="白边贴纸、扁平图标与精确图表的大画布科普",
        description="粗白描边贴纸化、蓝灰冷静底色、精确图表与大画布平移缩放串联信息。",
        palette=["#E9EEF2", "#334155", "#F8FAFC", "#FF5A36", "#2F6BFF", "#0F172A"],
        highlights=["白边贴纸", "数据图表", "大画布运镜"],
        preview="/styles/sticker-explainer.webp",
    ),
    StyleSpec(
        id="pixel-art",
        name="像素风",
        name_en="Pixel Art",
        tagline="大颗粒像素、有限色板与阶梯帧率的 8-bit 复古",
        description="像素精灵阵列、最近邻缩放、抖动渐变、视差卷轴与 8–12fps 阶梯动画。",
        palette=["#0B1026", "#1D2B53", "#FF004D", "#FFA300", "#FFEC27", "#29ADFF", "#FFF1E8"],
        highlights=["像素精灵", "有限色板", "阶梯帧率"],
        preview="/styles/pixel-art.webp",
    ),
    StyleSpec(
        id="hud",
        name="赛博 HUD",
        name_en="Cyberpunk HUD",
        tagline="青色霓虹线框、目标锁定框与数据流界面",
        description="科幻 FUI：线框生长、锁定框收缩、雷达扫描、等宽数据流与扫描线辉光。",
        palette=["#03161B", "#00E5FF", "#FF6A00", "#CFFAFF", "#FF3B30"],
        highlights=["霓虹线框", "雷达扫描", "等宽数据流"],
        preview="/styles/hud.webp",
    ),
)

ALL_STYLES: dict[str, StyleSpec] = {
    style.id: style for style in (DEFAULT_STYLE, *STYLES)
}


def list_styles() -> list[StyleSpec]:
    return [style for style in (DEFAULT_STYLE, *STYLES) if style.public]


def get_style(style_id: str | None) -> StyleSpec | None:
    if not style_id:
        return None
    return ALL_STYLES.get(style_id)


def effective_style_id(style_id: str | None) -> str:
    style = get_style(style_id)
    if style is None or not style.public:
        return DEFAULT_STYLE_ID
    return style.id


def effective_style(style_id: str | None) -> StyleSpec:
    return ALL_STYLES[effective_style_id(style_id)]


def normalize_style_ids(style_ids: Iterable[str] | None) -> list[str]:
    """保留公开风格、去重并维持用户选择顺序。"""
    normalized: list[str] = []
    for raw in style_ids or []:
        style = get_style(str(raw))
        if style is None or not style.public:
            continue
        if style.id not in normalized:
            normalized.append(style.id)
    return normalized


def _shot_identity(shot: Any) -> str:
    return str(getattr(shot, "id", None) or getattr(shot, "shot_id", "") or "")


def group_key_for_shot(shot: Any) -> str:
    """分镜组 key：有 continuity_group 用组名，否则该镜头单独成组。"""
    group = str(getattr(shot, "continuity_group", None) or "").strip()
    if group:
        return group
    return f"shot:{_shot_identity(shot)}"


def ordered_style_groups(
    shots: Iterable[Any],
    style_ids: Iterable[str] | None,
    group_styles: Mapping[str, str] | None = None,
) -> list[dict[str, Any]]:
    """按镜头顺序列出分镜组，并计算每组固定风格。

    已保存且仍在风格列表里的分组分配优先；其余分组按选择顺序循环分配。
    风格列表为空时全部回退到默认 Claude 暖纸。
    """
    ordered = sorted(shots, key=lambda shot: int(getattr(shot, "seq", 0)))
    selected = normalize_style_ids(style_ids)
    saved = dict(group_styles or {})
    groups: dict[str, dict[str, Any]] = {}
    for shot in ordered:
        key = group_key_for_shot(shot)
        info = groups.get(key)
        if info is None:
            continuity_group = str(
                getattr(shot, "continuity_group", None) or ""
            ).strip()
            info = {
                "key": key,
                "label": continuity_group
                or f"单镜头 #{int(getattr(shot, 'seq', 0))}",
                "shot_ids": [],
                "shot_seqs": [],
                "style_id": "",
            }
            groups[key] = info
        info["shot_ids"].append(_shot_identity(shot))
        info["shot_seqs"].append(int(getattr(shot, "seq", 0)))
    result = list(groups.values())
    for index, info in enumerate(result):
        if not selected:
            info["style_id"] = DEFAULT_STYLE_ID
            continue
        candidate = saved.get(info["key"])
        info["style_id"] = (
            candidate if candidate in selected else selected[index % len(selected)]
        )
    return result


def resolve_group_styles(
    shots: Iterable[Any],
    style_ids: Iterable[str] | None,
    group_styles: Mapping[str, str] | None = None,
) -> dict[str, str]:
    return {
        item["key"]: item["style_id"]
        for item in ordered_style_groups(shots, style_ids, group_styles)
    }


def shot_style_map(
    shots: Iterable[Any],
    style_ids: Iterable[str] | None,
    group_styles: Mapping[str, str] | None = None,
) -> dict[str, str]:
    shot_list = list(shots)
    groups = resolve_group_styles(shot_list, style_ids, group_styles)
    return {
        _shot_identity(shot): groups[group_key_for_shot(shot)]
        for shot in shot_list
    }
