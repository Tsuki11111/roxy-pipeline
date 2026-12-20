"""每镜头 Remotion TSX 生成、校验与持久化。"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.remotion import docker
from app.agents.remotion.models import (
    RemotionEpisodeMeta,
    RemotionShotMeta,
    ShotCodeOutput,
)
from app.agents.remotion.prompts import (
    load_pattern,
    load_prompt,
    load_skill,
    load_style_guide,
    load_system_prompt,
    prompt_hash,
)
from app.agents.remotion.patterns import get_pattern
from app.agents.remotion.planner import (
    VisualPlan,
    VisualPlanError,
    fallback_visual_plan,
    generate_visual_plan,
    plan_global_context,
    plan_input_hash,
    plan_neighbors,
    plan_section_context,
    plan_shot_context,
    validate_visual_plan,
)
from app.agents.remotion.progress import (
    increment_codegen_progress,
    set_codegen_phase,
    start_codegen_progress,
)
from app.agents.remotion.styles import (
    DEFAULT_STYLE_ID,
    StyleSpec,
    effective_style,
    normalize_style_ids,
    resolve_group_styles,
    shot_style_map,
)
from app.agents.remotion.web_images import (
    attach_web_images,
    load_web_index,
    persist_web_image_assets,
    restore_web_images,
    save_web_index,
    search_web_images_for_shot,
)
from app.agents.storyboard.render_spec import build_episode_render_spec
from app.core.config import active_llm_model, get_settings
from app.models.core import (
    Episode,
    EpisodeStatus,
    NodeRun,
    NodeStatus,
    RemotionShot,
    ScriptLine,
    Shot,
)
from app.providers.llm import LLMTruncatedError, build_llm, llm_thinking_override
from app.providers.llm_metrics import llm_episode_scope
from app.render.service import _char_timings_from_audio
from app.render.timeline import build_timeline
from app.storage.paths import PROJECT_ROOT
from app.workflow.cancel import TaskCancelled
from app.db.task import task_session
from app.workflow.outbox import enqueue_outbox

logger = logging.getLogger(__name__)
TEMPLATE_DIR = PROJECT_ROOT / "infra" / "remotion" / "template"


class RemotionError(RuntimeError):
    pass


class RemotionConflict(RemotionError):
    pass


class RemotionRequestError(RemotionError):
    pass


class RemotionPolicyError(RemotionError):
    pass


_CARD_RE = re.compile(r"from\s+['\"]\.\./components/Card['\"]|<Card\b")
_CAPTION_RE = re.compile(r"from\s+['\"]\.\./components/Caption['\"]|<Caption\b")
_LABEL_RE = re.compile(r"from\s+['\"]\.\./components/Label['\"]|<Label\b")
_BOARD_RE = re.compile(r"from\s+['\"]\.\./components/Board['\"]|<Board\b")
_TERMINAL_RE = re.compile(
    r"from\s+['\"]\.\./components/TerminalCard['\"]|<TerminalCard\b"
)
_PAPER_CARD_RE = re.compile(
    r"from\s+['\"]\.\./components/PaperCard['\"]|<PaperCard\b"
)
_TS_COMMENT_RE = re.compile(r"/\*[\s\S]*?\*/|//[^\n]*")
_HEX_COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
_ALLOWED_HEX_COLORS = {"#fff", "#ffffff", "#000", "#000000"}
_ALLOWED_FONT_SIZES = {20, 24, 28, 34, 42, 50, 68, 84, 132, 216}
_TYPOGRAPHY_IMPORT_RE = re.compile(
    r"from\s+['\"]\.\./components/typography['\"]"
)
_TYPOGRAPHY_COMPONENT_RE = re.compile(
    r"<(?:Headline|BodyText|Kicker|Tag|IconBadge|ScenePanel|SafeContent)\b"
)
_PROBE_ISSUE_RE = re.compile(
    r"\[probe\]\s+shot_(\d{4})\s+frame=[\d.]+:\s*(.+)"
)


def _strip_ts_comments(code: str) -> str:
    return _TS_COMMENT_RE.sub("", code)


def _check_design_system(code: str) -> None:
    stripped = _strip_ts_comments(code)
    if (
        not re.search(r"from\s+['\"]\.\./components/StyleTheme['\"]", stripped)
        or "useEpisodeStyle" not in stripped
        or not (
            re.search(r"useEpisodeStyle\s*\(\s*\)\s*\.\s*tokens", stripped)
            or re.search(r"\{\s*tokens\b", stripped)
        )
    ):
        raise RemotionPolicyError(
            "必须从 '../components/StyleTheme' 导入 useEpisodeStyle，并用 "
            "const t = useEpisodeStyle().tokens 读取当前风格 tokens；"
            "配色、描边、阴影、字体不得脱离风格 tokens。"
        )
    if (
        not _TYPOGRAPHY_IMPORT_RE.search(stripped)
        or not _TYPOGRAPHY_COMPONENT_RE.search(stripped)
    ):
        raise RemotionPolicyError(
            "必须从 '../components/typography' 导入并使用共享排版/版式组件"
            "（SafeContent / ScenePanel / Headline / BodyText / Kicker / Tag / IconBadge）；"
            "不要自己堆裸定位 div 和随意字号。"
        )
    if not re.search(r"from\s+['\"]\.\./components/Stage['\"]", stripped) or "<Stage" not in stripped:
        raise RemotionPolicyError(
            "必须使用 '../components/Stage' 的 <Stage> 作为舞台根节点，背景由 Stage 按当前风格渲染。"
        )
    bad_hex = sorted(
        {
            match.group(0).lower()
            for match in _HEX_COLOR_RE.finditer(stripped)
            if match.group(0).lower() not in _ALLOWED_HEX_COLORS
        }
    )
    if bad_hex:
        raise RemotionPolicyError(
            "禁止裸 hex 颜色（" + "、".join(bad_hex[:6]) + "）；"
            "请全部改用 useEpisodeStyle().tokens（如 t.accent / t.ink / t.surface）；"
            "只允许纯白 #ffffff 与纯黑 #000000（或 #fff/#000）作特殊对比。"
        )
    for match in re.finditer(
        r"fontFamily\s*[:=]\s*\{?\s*(['\"`])([^'\"`]+)\1", stripped
    ):
        raise RemotionPolicyError(
            "禁止手写 fontFamily 字面量（"
            + match.group(2)[:40]
            + "）；必须使用 tokens 的 fontDisplay / fontBody / fontMono"
            "（或从 ../theme 导入 FONT_FAMILY/FONT_SERIF/FONT_MONO），"
            "通常直接用 typography 组件即可。"
        )
    bad_sizes: list[str] = []
    for match in re.finditer(
        r"fontSize\s*[:=]\s*\{?\s*['\"]?(\d+(?:\.\d+)?)", stripped
    ):
        raw = match.group(1)
        value = float(raw)
        if value != int(value) or int(value) not in _ALLOWED_FONT_SIZES:
            bad_sizes.append(raw)
    if bad_sizes:
        allowed = "、".join(str(size) for size in sorted(_ALLOWED_FONT_SIZES))
        found = "、".join(list(dict.fromkeys(bad_sizes))[:6])
        raise RemotionPolicyError(
            f"禁止随意字号（{found}）；请优先用 typography 组件的 size"
            "（hero/display/title/headline/subtitle/lead/body/small/caption/micro），"
            f"直接写 fontSize 时只允许：{allowed}。"
        )


def _check_sequence_timing(code: str, payload: dict) -> None:
    stripped = _strip_ts_comments(code)
    if "line_timings" in stripped:
        raise RemotionPolicyError(
            "不要直接在 TSX 中引用 line_timings（它只是输入 JSON 数据，不在代码作用域内）；"
            "请把每句的 start_frame/end_frame 抄成常量（如 const LINES = [{from: 0, to: 62}, ...]），"
            "再用 LINES[i].from 传给 <Sequence>。"
        )
    line_timings = payload.get("line_timings")
    if not isinstance(line_timings, list) or len(line_timings) < 2:
        return
    if "<Sequence" in stripped:
        return
    raise RemotionPolicyError(
        f"本镜头包含 {len(line_timings)} 句台词，必须使用 remotion 的 "
        "<Sequence from={...}> 按 line_timings 的 start_frame/end_frame 分句编排"
        "入场与切换（第一句从 0 帧开始，后续句在各自 start_frame 触发对应画面），"
        "不要凭固定帧猜节奏。"
    )


def _check_character_motion(code: str, payload: dict) -> None:
    if not payload.get("character"):
        return
    if "components/Character" not in code:
        raise RemotionPolicyError(
            "输入有 character，必须画出 Roxy，并使用带动效的 Character 组件。"
        )
    block = re.search(r"<Character\b[\s\S]*?/>", code)
    if block is None:
        raise RemotionPolicyError("Character 必须是自闭合组件 <Character ... />。")
    attrs = block.group(0)
    for attr in ("offsetX", "opacity", "scale", "rotate"):
        match = re.search(rf"{attr}=\{{([^}}]*)\}}", attrs)
        if match and not re.fullmatch(
            r"\s*-?\d+(\.\d+)?\s*", match.group(1)
        ):
            return
    raise RemotionPolicyError(
        "角色不能静止：Character 必须加入场/呼吸/手势动效，"
        "offsetX/opacity/scale/rotate 使用 spring、interpolate 或 Math.sin 计算，"
        "不能只写 src/side/height。"
    )


def _check_layering(code: str) -> None:
    character_blocks = re.findall(r"<Character\b[\s\S]*?/>", code)
    for block in character_blocks:
        for value in re.findall(r"zIndex=\{(-?\d+)\}", block):
            if int(value) > 5:
                raise RemotionPolicyError(
                    "角色 zIndex 不能超过 5；文字与图示必须在角色上方，"
                    "避免被角色遮挡。"
                )
        for value in re.findall(r"zIndex\s*:\s*(-?\d+)", block):
            if int(value) > 5:
                raise RemotionPolicyError(
                    "角色 style.zIndex 不能超过 5；文字与图示必须在角色上方。"
                )


def _check_layout(code: str, payload: dict) -> None:
    character = payload.get("character")
    side = character.get("position") if character else None
    if side not in {"left", "right", "center"}:
        return

    def numeric(attrs: str, name: str) -> int | None:
        match = re.search(rf"\b{name}=\{{(-?\d+)\}}", attrs)
        if match:
            return int(match.group(1))
        match = re.search(rf"\b{name}=['\"](-?\d+)['\"]", attrs)
        return int(match.group(1)) if match else None

    def violation(x: int | None, width: int | None) -> str | None:
        if x is None:
            return None
        right = x + width if width is not None else None
        if side == "left" and x < 840:
            return f"内容 x={x} 进入角色区域；角色在左时所有图示/文字必须 x ≥ 840"
        if side == "right" and right is not None and right > 1080:
            return (
                f"内容右边界 {right} 进入角色区域；"
                "角色在右时所有图示/文字右边界必须 ≤ 1080"
            )
        if side == "right" and right is None and x > 1080:
            return f"内容 x={x} 进入角色区域；角色在右时所有图示/文字必须 x ≤ 1080"
        if side == "center":
            overlaps = (
                (right is not None and x < 1300 and right > 620)
                or (right is None and 620 <= x <= 1300)
            )
            if overlaps:
                return (
                    f"内容 x={x}–{right} 与中间角色重叠；"
                    "角色居中时图示/文字必须放在左侧 x ≤ 600 或右侧 x ≥ 1320"
                )
        return None

    def inside_svg(position: int) -> bool:
        prefix = code[:position]
        return len(re.findall(r"<svg\b", prefix)) > len(re.findall(r"</svg>", prefix))

    for match in re.finditer(r"<([A-Z][A-Za-z0-9]*)\b([^>]*?)/?>", code):
        tag, attrs = match.group(1), match.group(2)
        if tag in {"Character", "Stage", "Sequence", "AbsoluteFill"}:
            continue
        if inside_svg(match.start()):
            continue
        x = numeric(attrs, "x")
        if x is None:
            x = numeric(attrs, "left")
        issue = violation(x, numeric(attrs, "width"))
        if issue:
            raise RemotionPolicyError(issue + "；角色与图示/文字不得有任何交集。")


def _check_continuity(code: str, payload: dict) -> str | None:
    continuity = payload.get("continuity") or {}
    scene = continuity.get("scene") or {}
    entities = scene.get("entities") if isinstance(scene, dict) else None
    if not isinstance(entities, list):
        return None
    ids = [
        str(entity["id"])
        for entity in entities
        if isinstance(entity, dict) and entity.get("id")
    ]
    def has_marker(entity_id: str) -> bool:
        if f'data-entity="{entity_id}"' in code or f"data-entity='{entity_id}'" in code:
            return True
        if f"data-entity={{`{entity_id}`}}" in code:
            return True
        if re.search(r"data-entity=\{[^}]+\}", code):
            return bool(
                re.search(rf"""(['"`]){re.escape(entity_id)}\1""", code)
            )
        return False

    missing = [
        entity_id for entity_id in dict.fromkeys(ids) if not has_marker(entity_id)
    ]
    if missing:
        return (
            "视觉连续性不足：同组镜头必须复用实体 "
            + "、".join(missing)
            + " 的造型，并为对应 SVG/元素加 data-entity=\"<id>\" 标记。"
        )
    return None


def _check_motifs(code: str, payload: dict) -> None:
    shot_plan = payload.get("shot_plan")
    if not isinstance(shot_plan, dict):
        return
    motif_ids = shot_plan.get("motif_ids")
    if not isinstance(motif_ids, list):
        return
    missing: list[str] = []
    for raw in motif_ids:
        motif_id = str(raw).strip()
        if not motif_id:
            continue
        if (
            f'data-motif="{motif_id}"' in code
            or f"data-motif='{motif_id}'" in code
        ):
            continue
        if re.search(r"data-motif=\{[^}]+\}", code) and re.search(
            rf"""(['"`]){re.escape(motif_id)}\1""", code
        ):
            continue
        missing.append(motif_id)
    if missing:
        raise RemotionPolicyError(
            "视觉规划要求出现母题 "
            + "、".join(missing)
            + '，请按全片规划造型绘制，并在对应节点加 data-motif="<母题 id>" 标记。'
        )


def _sha_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


async def _codegen_cancelled(episode_id: str) -> bool:
    async with task_session() as session:
        episode = await session.get(Episode, episode_id)
        if episode is None:
            return True
        meta = episode.remotion_meta or {}
        return bool(
            episode.status == EpisodeStatus.CANCELLED
            or meta.get("cancel_requested")
        )


async def _wait_cancel(episode_id: str, cancel_check) -> None:
    while True:
        if await cancel_check():
            return
        await asyncio.sleep(3)


def _project_path(value: str) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path = path.resolve()
    if not path.is_relative_to(PROJECT_ROOT) or not path.is_file():
        raise RemotionRequestError(f"asset not found: {value}")
    return path


def _relative_workdir(workdir: Path) -> str:
    resolved = workdir.resolve()
    if resolved.is_relative_to(PROJECT_ROOT):
        return resolved.relative_to(PROJECT_ROOT).as_posix()
    return str(resolved)


def _component_name(seq: int) -> str:
    return f"Shot_{seq:04d}"


def _composition_id(seq: int) -> str:
    # Remotion composition IDs may not contain underscores.
    return f"Shot-{seq:04d}"


def _code_path(seq: int) -> str:
    return f"src/shots/shot_{seq:04d}.tsx"


def _asset_map(workdir: Path, spec) -> tuple[dict[str, str], dict[str, str]]:
    public = workdir / "public" / "assets"
    public.mkdir(parents=True, exist_ok=True)
    paths: set[str] = {spec.background, spec.floor}
    for shot in spec.shots:
        if shot.bg:
            paths.add(shot.bg)
        if shot.floor:
            paths.add(shot.floor)
        if shot.character:
            paths.add(shot.character.image)
        if shot.overlay:
            paths.add(shot.overlay.image)
    mapped: dict[str, str] = {}
    checksums: dict[str, str] = {}
    for raw in sorted(paths):
        source = _project_path(raw)
        checksum = _sha_file(source)
        suffix = source.suffix.lower() or ".png"
        name = f"{checksum[:16]}{suffix}"
        target = public / name
        if not target.exists() or _sha_file(target) != checksum:
            shutil.copy2(source, target)
        if raw == spec.background:
            shutil.copy2(source, public / "background.png")
        if raw == spec.floor:
            shutil.copy2(source, public / "floor.png")
        mapped[raw] = f"assets/{name}"
        checksums[raw] = checksum
    return mapped, checksums


def _prune_stale_template_files(workdir: Path) -> None:
    for relative in ("scripts", "src/components"):
        source_dir = TEMPLATE_DIR / relative
        target_dir = workdir / relative
        if not target_dir.is_dir():
            continue
        expected = {
            path.relative_to(TEMPLATE_DIR)
            for path in source_dir.rglob("*")
            if path.is_file()
        }
        for path in target_dir.rglob("*"):
            if path.is_file() and path.relative_to(workdir) not in expected:
                path.unlink()


def _prepare_workdir(episode_id: str) -> Path:
    workdir = docker.workdir_for(episode_id)
    workdir.mkdir(parents=True, exist_ok=True)
    _prune_stale_template_files(workdir)
    shutil.copytree(TEMPLATE_DIR, workdir, dirs_exist_ok=True)
    (workdir / "public" / "assets").mkdir(parents=True, exist_ok=True)
    (workdir / "out").mkdir(parents=True, exist_ok=True)
    (workdir / "src" / "shots").mkdir(parents=True, exist_ok=True)
    # copytree 会把模板目录的旧 mtime 复制到工作目录，导致清理任务误判为过期
    os.utime(workdir, None)
    return workdir


def _shot_line_timings(item, fps: int) -> list[dict[str, Any]]:
    shot = item.shot
    duration_ms = max(1, item.end_ms - item.start_ms)
    windows: list[tuple[str, int, str, int, int]] = []
    if shot.lines:
        total = sum(max(1, line.duration_ms) for line in shot.lines)
        gap = max(0, duration_ms - total)
        per_gap = gap // max(1, len(shot.lines))
        cursor = 0
        for index, line in enumerate(shot.lines):
            span = max(1, line.duration_ms) + per_gap
            line_end = (
                duration_ms
                if index == len(shot.lines) - 1
                else min(duration_ms, cursor + span)
            )
            windows.append(
                (line.line_id, int(line.seq or index + 1), line.text, cursor, line_end)
            )
            cursor = line_end
    else:
        windows.append(("", 1, shot.narration, 0, duration_ms))

    timings: list[dict[str, Any]] = []
    count = len(windows)
    for index, (line_id, seq, text, start_ms, end_ms) in enumerate(windows, start=1):
        start_ms = max(0, min(duration_ms, start_ms))
        end_ms = min(duration_ms, max(start_ms + 1, end_ms))
        if index == count:
            end_ms = duration_ms
        start_frame = max(
            0, min(item.frame_count - 1, round(start_ms * fps / 1000))
        )
        if index == count:
            end_frame = item.frame_count
        else:
            end_frame = max(
                start_frame + 1,
                min(item.frame_count, round(end_ms * fps / 1000)),
            )
        timings.append(
            {
                "index": index,
                "seq": seq,
                "line_id": line_id,
                "text": text,
                "start_ms": start_ms,
                "end_ms": end_ms,
                "start_frame": start_frame,
                "end_frame": end_frame,
                "duration_frames": max(1, end_frame - start_frame),
            }
        )
    return timings


def _episode_context(episode: Episode) -> dict[str, Any]:
    meta = episode.script_meta or {}
    return {
        "title": episode.title,
        "topic": episode.topic,
        "summary": meta.get("summary", ""),
        "outline": json.dumps(meta.get("outline") or [], ensure_ascii=False, indent=2),
    }


def _shot_payload(
    item,
    *,
    spec,
    mapped: dict[str, str],
    checksums: dict[str, str],
    previous_tail: str,
    style: StyleSpec | None = None,
    visual_plan: dict[str, Any] | None = None,
    shot_plan: dict[str, Any] | None = None,
    section_plan: dict[str, Any] | None = None,
    neighbors: dict[str, Any] | None = None,
) -> dict[str, Any]:
    shot = item.shot
    relevant: set[str] = {shot.bg or spec.background, shot.floor or spec.floor}
    character = None
    if shot.character is not None:
        relevant.add(shot.character.image)
        character = {
            "static_file": mapped[shot.character.image],
            "position": shot.character.position,
            "height_px": shot.character.height_px,
            "bottom": shot.character.bottom,
            "anchor_y": shot.character.anchor_y,
            "scale": shot.character.scale,
        }
    overlay = None
    if shot.overlay is not None:
        relevant.add(shot.overlay.image)
        overlay = {
            "static_file": mapped[shot.overlay.image],
            "position": shot.overlay.position,
            "width_px": shot.overlay.width_px,
            "bottom": shot.overlay.bottom,
            "opacity": shot.overlay.opacity,
            "blend": shot.overlay.blend,
        }
    assets = [
        {
            "source": raw,
            "static_file": mapped[raw],
            "checksum": checksums[raw],
        }
        for raw in sorted(relevant)
        if raw in mapped
    ]
    continuity = None
    if shot.continuity_group:
        continuity = {
            "group": shot.continuity_group,
            "scene": shot.scene or {},
            "line_texts": [line.text for line in shot.lines],
        }

    style_meta = style or effective_style(None)
    return {
        "component_name": _component_name(shot.seq),
        "composition_id": _composition_id(shot.seq),
        "shot_id": shot.shot_id,
        "seq": shot.seq,
        "section": shot.section,
        "narration": shot.narration,
        "duration_ms": shot.duration_ms,
        "frame_count": item.frame_count,
        "fps": spec.fps,
        "width": spec.width,
        "height": spec.height,
        "style": {
            "id": style_meta.id,
            "name": style_meta.name,
            "name_en": style_meta.name_en,
            "palette": style_meta.palette,
            "highlights": style_meta.highlights,
        },
        "card": (
            {
                "type": shot.card.type,
                "text": shot.card.text,
                "style": shot.card.style,
            }
            if shot.card is not None
            else None
        ),
        "character": character,
        "overlay": overlay,
        "background": mapped.get(shot.bg or spec.background),
        "floor": mapped.get(shot.floor or spec.floor),
        "subtitle_chunks": [
            {"text": chunk.text, "start_ms": chunk.start_ms, "end_ms": chunk.end_ms}
            for chunk in item.chunks
        ],
        "line_timings": _shot_line_timings(item, spec.fps),
        "previous_tail": previous_tail,
        "continuity": continuity,
        "visual_plan": visual_plan,
        "shot_plan": shot_plan,
        "section_plan": section_plan,
        "neighbors": neighbors,
        "assets": assets,
    }


def _root_source(
    rows: list[RemotionShot],
    shot_by_id: dict[str, Shot],
    frame_counts: dict[str, int],
    spec,
    subtitles_by_shot: dict[str, list[dict]],
    shot_style_ids: dict[str, str],
) -> str:
    imports: list[str] = ["import {StyleProvider} from './components/StyleTheme';"]
    wrappers: list[str] = []
    compositions: list[str] = []
    needs_subtitles = False
    for row in sorted(rows, key=lambda item: shot_by_id[item.shot_id].seq):
        shot = shot_by_id[row.shot_id]
        name = _component_name(shot.seq)
        composition_id = _composition_id(shot.seq)
        style_literal = json.dumps(
            shot_style_ids.get(row.shot_id, DEFAULT_STYLE_ID)
        )
        imports.append(f"import {{{name}}} from './shots/shot_{shot.seq:04d}';")
        component = f"{name}Frame"
        chunks = subtitles_by_shot.get(row.shot_id) or []
        if chunks:
            needs_subtitles = True
            subtitle_line = (
                f"\n    <SubtitleTrack chunks="
                f"{{{json.dumps(chunks, ensure_ascii=False)}}} />"
            )
        else:
            subtitle_line = ""
        wrappers.append(
            f"const {component} = () => (\n"
            f"  <StyleProvider styleId={{{style_literal}}}>\n"
            f"    <{name} />{subtitle_line}\n"
            f"  </StyleProvider>\n"
            f");"
        )
        frames = max(1, frame_counts.get(row.shot_id, 1))
        compositions.append(
            f'      <Composition id="{composition_id}" component={{{component}}} '
            f"durationInFrames={{{frames}}} fps={{{spec.fps}}} "
            f"width={{{spec.width}}} height={{{spec.height}}} />"
        )
    if needs_subtitles:
        imports.append("import {SubtitleTrack} from './components/SubtitleTrack';")
    return "\n".join(
        [
            "import {Composition} from 'remotion';",
            *imports,
            "",
            *wrappers,
            "export const RemotionRoot = () => (",
            "  <>",
            *compositions,
            "  </>",
            ");",
            "",
        ]
    )


async def _generate_one(
    llm,
    *,
    context: dict[str, Any],
    payload: dict[str, Any],
    style_guide: str = "",
    error_feedback: str = "",
    instruction: str = "",
    current_code: str = "",
    max_tokens: int | None = None,
) -> ShotCodeOutput:
    shot_plan = payload.get("shot_plan")
    if not isinstance(shot_plan, dict):
        shot_plan = {}
    visual_plan = payload.get("visual_plan")
    neighbors = payload.get("neighbors")
    pattern_id = str(shot_plan.get("pattern") or "")
    pattern_spec = get_pattern(pattern_id)
    if pattern_spec is not None:
        pattern_name = pattern_spec.name
        pattern_recipe = load_pattern(pattern_id)
    else:
        pattern_name = "未指定构图模式"
        pattern_recipe = (
            "（本镜头没有指定构图模式，请按全片视觉规划、剧集上下文和当前风格指南自行组织画面。）"
        )
    shot_prompt_payload = {
        key: value
        for key, value in payload.items()
        if key not in {"visual_plan", "shot_plan", "section_plan", "neighbors"}
    }
    prompt = load_prompt(
        "generate_shot.md",
        title=context["title"],
        topic=context["topic"],
        summary=context["summary"],
        outline=context["outline"],
        shot_json=json.dumps(shot_prompt_payload, ensure_ascii=False, indent=2),
        assets_json=json.dumps(payload["assets"], ensure_ascii=False, indent=2),
        previous_tail=payload["previous_tail"] or "无",
        error_feedback=error_feedback or "无",
        component_name=payload["component_name"],
        style_guide=style_guide or "（未指定，按默认 Claude 暖纸风格）",
        visual_plan_json=(
            json.dumps(visual_plan, ensure_ascii=False, indent=2)
            if visual_plan
            else "无（未启用全片视觉规划，按镜头内容自主构图）"
        ),
        shot_plan_json=(
            json.dumps(
                {"shot": shot_plan, "section": payload.get("section_plan")},
                ensure_ascii=False,
                indent=2,
            )
            if shot_plan
            else "无"
        ),
        pattern_name=pattern_name,
        pattern_recipe=pattern_recipe,
        neighbors_json=(
            json.dumps(neighbors, ensure_ascii=False, indent=2)
            if neighbors
            else "无"
        ),
    )
    if instruction:
        prompt = (
            f"{prompt}\n\n## 修改现有镜头\n"
            "这不是从零生成，而是在下面的当前 TSX 上做定向修改。"
            "保留 component_name、可用资产、整体布局和未涉及的视觉连续性，"
            "只落实修改要求；输出完整更新后的 TSX。\n\n"
            f"当前 TSX：\n```tsx\n{current_code}\n```\n\n"
            f"修改要求：\n{instruction}\n"
        )
    raw = await llm.chat_json(
        load_system_prompt(),
        prompt,
        temperature=0.4,
        max_tokens=(
            max_tokens
            if max_tokens is not None
            else get_settings().remotion_shot_max_tokens
        ),
    )
    data = json.loads(raw) if isinstance(raw, str) else raw
    result = ShotCodeOutput.model_validate(data)
    if result.component_name != payload["component_name"]:
        raise RemotionError(
            f"component mismatch: {result.component_name} != {payload['component_name']}"
        )
    code = result.code.strip()
    if code.startswith("```"):
        code = code.split("\n", 1)[-1]
        if code.rstrip().endswith("```"):
            code = code.rstrip()[: -3]
    code = code.strip()
    if _CARD_RE.search(code):
        raise RemotionPolicyError(
            "不要使用 Card 组件；旧卡片组件已移除，画面文字按当前视频风格指南直接设计并融入画面。"
        )
    if _CAPTION_RE.search(code):
        raise RemotionPolicyError(
            "不要使用 Caption；画面文字按当前视频风格指南直接设计并融入画面。"
        )
    if _LABEL_RE.search(code):
        raise RemotionPolicyError(
            "不要使用 Label 关键词标签；画面文字按当前视频风格指南直接设计并融入画面。"
        )
    if _BOARD_RE.search(code):
        raise RemotionPolicyError(
            "不要使用 Board 黑板卡；画面文字按当前视频风格指南直接设计并融入画面。"
        )
    if _TERMINAL_RE.search(code):
        raise RemotionPolicyError(
            "不要使用 TerminalCard；画面文字按当前视频风格指南直接设计并融入画面。"
        )
    if _PAPER_CARD_RE.search(code):
        raise RemotionPolicyError(
            "不要使用 PaperCard；统一卡片组件已移除，画面文字按当前视频风格指南直接设计并融入画面。"
        )
    _check_character_motion(code, payload)
    _check_layering(code)
    _check_layout(code, payload)
    _check_motifs(code, payload)
    _check_design_system(code)
    _check_sequence_timing(code, payload)
    return result.model_copy(update={"code": code})


async def _upsert_shot_row(
    session: AsyncSession,
    *,
    episode_id: str,
    shot_id: str,
    composition_id: str,
    code_hash: str,
    code_path: str,
    input_hash: str,
    prompt_hash_value: str,
    model: str,
    image_digest: str | None,
    status: str,
    error: str | None,
) -> RemotionShot:
    row = await session.scalar(
        select(RemotionShot).where(RemotionShot.shot_id == shot_id)
    )
    if row is None:
        row = RemotionShot(
            episode_id=episode_id,
            shot_id=shot_id,
            composition_id=composition_id,
            code_hash=code_hash,
            code_path=code_path,
            input_hash=input_hash,
            status=status,
            error=error,
            attempts=1,
            prompt_hash=prompt_hash_value,
            model=model,
            image_digest=image_digest,
        )
        session.add(row)
    else:
        row.composition_id = composition_id
        row.code_hash = code_hash
        row.code_path = code_path
        row.input_hash = input_hash
        row.status = status
        row.error = error
        row.attempts += 1
        row.prompt_hash = prompt_hash_value
        row.model = model
        row.image_digest = image_digest
    await session.flush()
    return row


def _write_root(
    workdir: Path,
    rows: list[RemotionShot],
    shot_by_id: dict[str, Shot],
    frame_counts: dict[str, int],
    spec,
    subtitles_by_shot: dict[str, list[dict]],
    shot_style_ids: dict[str, str],
) -> None:
    ready = [
        row
        for row in rows
        if row.status != "FAILED" and (workdir / row.code_path).is_file()
    ]
    (workdir / "src" / "Root.tsx").write_text(
        _root_source(
            ready, shot_by_id, frame_counts, spec, subtitles_by_shot, shot_style_ids
        ),
        encoding="utf-8",
    )


def _meta_from_rows(
    episode: Episode,
    rows: list[RemotionShot],
    workdir: Path,
    total_shots: int,
    *,
    style_ids: list[str],
    group_styles: dict[str, str],
) -> RemotionEpisodeMeta:
    settings = get_settings()
    shot_meta = {
        row.shot_id: RemotionShotMeta(
            composition_id=row.composition_id,
            code_hash=row.code_hash,
            code_path=row.code_path,
            status=row.status,
            error=row.error,
            input_hash=row.input_hash,
            prompt_hash=row.prompt_hash,
            model=row.model,
            image_digest=row.image_digest,
        )
        for row in rows
    }
    all_ready = (
        len(rows) == total_shots
        and total_shots > 0
        and all(row.status == "READY" for row in rows)
    )
    return RemotionEpisodeMeta(
        enabled=all_ready,
        status="ready" if all_ready else "partial",
        work_dir=_relative_workdir(workdir),
        version=settings.remotion_version,
        image_digest=docker.image_digest(),
        model=active_llm_model(settings),
        skill_hash=hashlib.sha256(load_skill().encode("utf-8")).hexdigest(),
        prompt_hash=prompt_hash(),
        visual_plan_hash=episode.visual_plan_hash,
        style_ids=style_ids,
        group_styles=group_styles,
        generated_at=datetime.now(timezone.utc).isoformat(),
        shots=shot_meta,
    )


async def generate_remotion_code(
    session: AsyncSession,
    episode_id: str,
    node_run_id: str,
    *,
    shot_ids: list[str] | None = None,
    instructions: dict[str, str] | None = None,
    cancel_check=None,
) -> dict:
    settings = get_settings()
    episode = await session.get(Episode, episode_id, with_for_update=True)
    node = await session.get(NodeRun, node_run_id)
    if episode is None or node is None:
        raise RemotionError("episode/node not found")
    if not settings.remotion_enabled:
        raise RemotionRequestError("Remotion rendering is disabled")

    lines = list(
        await session.scalars(
            select(ScriptLine)
            .where(ScriptLine.episode_id == episode_id)
            .order_by(ScriptLine.seq)
        )
    )
    shots = list(
        await session.scalars(
            select(Shot)
            .where(Shot.episode_id == episode_id)
            .order_by(Shot.seq)
        )
    )
    if not shots:
        raise RemotionError("episode has no shots")
    if len(shots) > settings.remotion_codegen_max_shots:
        raise RemotionRequestError(
            f"too many shots: {len(shots)} > {settings.remotion_codegen_max_shots}"
        )

    spec = await build_episode_render_spec(
        session,
        episode,
        char_timings_by_line=_char_timings_from_audio(episode),
    )
    timeline = build_timeline(spec)
    workdir = _prepare_workdir(episode_id)
    mapped, checksums = _asset_map(workdir, spec)
    web_index = load_web_index(workdir)
    context = _episode_context(episode)
    shot_by_id = {shot.id: shot for shot in shots}
    timeline_by_id = {item.shot.shot_id: item for item in timeline.shots}
    requested = set(shot_ids) if shot_ids else None
    existing_rows = list(
        await session.scalars(
            select(RemotionShot).where(RemotionShot.episode_id == episode_id)
        )
    )
    existing = {row.shot_id: row for row in existing_rows}
    prompt_hash_value = prompt_hash()
    model = active_llm_model(settings)
    image_digest = docker.image_digest()
    selected_style_ids = normalize_style_ids(episode.style_ids)
    shot_styles = shot_style_map(shots, selected_style_ids, episode.group_styles)
    effective_group_styles = resolve_group_styles(
        shots, selected_style_ids, episode.group_styles
    )
    style_guides = {
        style_id: load_style_guide(style_id)
        for style_id in {*shot_styles.values(), DEFAULT_STYLE_ID}
    }

    shot_infos = [
        {
            "seq": int(item.shot.seq),
            "shot_id": item.shot.shot_id,
            "section": item.shot.section or "",
            "narration": item.shot.narration or "",
            "card": (
                {"type": item.shot.card.type, "text": item.shot.card.text}
                if item.shot.card is not None
                else None
            ),
            "has_character": item.shot.character is not None,
            "character_position": (
                item.shot.character.position if item.shot.character else None
            ),
            "continuity_group": item.shot.continuity_group or None,
            "scene": item.shot.scene or None,
            "line_count": len(item.shot.lines) or 1,
            "lines": [
                {
                    "line_id": line.line_id,
                    "seq": int(line.seq or index),
                    "text": line.text,
                }
                for index, line in enumerate(item.shot.lines, start=1)
            ],
        }
        for item in timeline.shots
    ]
    line_counts = {
        int(item.shot.seq): max(1, len(item.shot.lines)) for item in timeline.shots
    }
    llm = build_llm()
    active_plan: VisualPlan | None = None
    if settings.remotion_visual_plan_enabled:
        expected_seqs = [info["seq"] for info in shot_infos]
        plan_hash = plan_input_hash(context, shot_infos, model)
        if (
            isinstance(episode.visual_plan, dict)
            and episode.visual_plan_hash == plan_hash
        ):
            try:
                active_plan = validate_visual_plan(
                    episode.visual_plan,
                    expected_seqs,
                    line_counts=line_counts,
                )
            except VisualPlanError as exc:
                logger.warning(
                    "cached visual plan invalid episode=%s error=%s",
                    episode_id,
                    exc,
                )
                active_plan = None
        if active_plan is None:
            try:
                plan_thinking_enabled = bool(settings.remotion_plan_thinking_enabled)
                plan_max_tokens = settings.remotion_plan_max_tokens
                if (
                    plan_thinking_enabled
                    and getattr(llm, "provider", None) == "deepseek"
                ):
                    plan_max_tokens += settings.remotion_thinking_token_budget
                with llm_episode_scope(episode_id), llm_thinking_override(
                    enabled=plan_thinking_enabled,
                    reasoning_effort=settings.remotion_plan_reasoning_effort or None,
                ):
                    active_plan = await generate_visual_plan(
                        llm,
                        context=context,
                        shot_infos=shot_infos,
                        max_tokens=plan_max_tokens,
                    )
            except Exception as exc:
                logger.warning(
                    "visual plan generation failed; using fallback episode=%s error=%s",
                    episode_id,
                    exc,
                )
                active_plan = fallback_visual_plan(context, shot_infos)
            episode.visual_plan = active_plan.model_dump()
            episode.visual_plan_hash = plan_hash
            await session.flush()
    plan_global = plan_global_context(active_plan) if active_plan else None

    payloads: list[dict] = []
    previous_tail = ""
    for item in timeline.shots:
        style_id = shot_styles.get(item.shot.shot_id, DEFAULT_STYLE_ID)
        seq = int(item.shot.seq)
        payload = _shot_payload(
            item,
            spec=spec,
            mapped=mapped,
            checksums=checksums,
            previous_tail=previous_tail,
            style=effective_style(style_id),
            visual_plan=plan_global,
            shot_plan=plan_shot_context(active_plan, seq),
            section_plan=plan_section_context(
                active_plan, item.shot.section or ""
            ),
            neighbors=plan_neighbors(active_plan, seq),
        )
        if item.shot.shot_id in web_index:
            restored = restore_web_images(workdir, web_index[item.shot.shot_id])
            if restored:
                web_index[item.shot.shot_id] = restored
                attach_web_images(payload, restored)
            else:
                web_index.pop(item.shot.shot_id, None)
        instruction = (instructions or {}).get(item.shot.shot_id)
        if instruction:
            row = existing.get(item.shot.shot_id)
            current_code = ""
            if row is not None and row.code_path:
                path = (workdir / row.code_path).resolve()
                if path.is_relative_to(workdir.resolve()) and path.is_file():
                    current_code = path.read_text(encoding="utf-8", errors="replace")
            payload["revision"] = {
                "instruction": instruction,
                "current_code": current_code,
            }
        if requested is None or item.shot.shot_id in requested:
            payloads.append(payload)
        previous_tail = item.shot.narration[-40:]

    groups: dict[str, list[dict]] = {}
    for payload in payloads:
        continuity = payload.get("continuity") or {}
        group_key = continuity.get("group") or f"shot:{payload['shot_id']}"
        groups.setdefault(str(group_key), []).append(payload)

    await start_codegen_progress(episode_id, len(payloads))
    semaphore = asyncio.Semaphore(max(1, settings.remotion_codegen_concurrency))

    def _retry_feedback(error: Exception, previous: str) -> str:
        message = str(error).strip() or error.__class__.__name__
        parts: list[str] = []
        if previous:
            parts.append(previous)
        if isinstance(error, LLMTruncatedError):
            parts.append(
                "上一次输出超过 max_tokens 被截断。请严格精简：单镜头 TSX 代码"
                "≤7000 字符 / 180 行，可复用 ../components/motion、Glyph、shapes "
                "缩短代码，删除重复图形、冗长数组和多余样式，"
                "只保留必要元素；只输出一个合法 JSON 对象，不要解释。"
            )
        else:
            if any(
                token in message
                for token in ("进入角色区域", "与中间角色重叠", "右边界")
            ):
                parts.append(
                    "请调整布局：角色在左时所有图示和文字组件必须整体放在 "
                    "x ≥ 840 的安全区（建议用 SafeContent characterSide=\"left\"，"
                    "统一 x=900 / width=860），"
                    "不要出现 x={0} 或 left={0}；角色在右时右边界 ≤ 1080；"
                    "角色居中时放在左侧 x ≤ 600 或右侧 x ≥ 1320。"
                )
            if any(
                token in message
                for token in (
                    "文字重叠",
                    "图形与角色重叠",
                    "文字与角色重叠",
                    "超出画面",
                    "底部字幕区",
                    "字号过小",
                    "字体不合规",
                    "内容元素过少",
                    "占位过小",
                    "没有可见内容",
                )
            ):
                parts.append(
                    "这是沙箱关键帧布局探针给出的几何检查失败：请按 1920×1080 坐标重新排版，"
                    "用 SafeContent 限定内容区、ScenePanel 限定主场景板；"
                    "文字用 typography 组件（Headline/BodyText/Kicker/Tag）控制层级，"
                    "所有文字/图形留在 x 60–1860、y 100–920 安全区内，"
                    "与角色至少留 40px 间距，元素之间至少留 24px 间距，"
                    "不要用大面积空白或只有一两个元素的敷衍构图。"
                )
            if any(
                token in message
                for token in ("裸 hex", "随意字号", "fontFamily", "typography", "tokens")
            ):
                parts.append(
                    "请严格遵守设计系统：从 '../components/typography' 导入共享组件并实际使用，"
                    "从 useEpisodeStyle().tokens 取色/字体，删除所有裸 hex 颜色和字面量 fontFamily，"
                    "直接把 fontSize 限定在 typography 的 10 级字号内（20/24/28/34/42/50/68/84/132/216）。"
                )
            if "Sequence" in message or "line_timings" in message:
                parts.append(
                    "请按输入里的 line_timings 逐句编排：第一句从 0 帧开始，"
                    "后续每句用 <Sequence from={line_timings[i].start_frame}> 包裹对应阶段的画面，"
                    "把入场/切换对齐到句子起点，最后一阶段保持到镜头结束。"
                )
            parts.append(f"请修正以下问题并输出完整可运行的 TSX：{message}")
        return "\n".join(parts)

    def _shot_thinking(
        attempt: int, *, escalated: bool = False
    ) -> tuple[bool, str | None, int]:
        if settings.remotion_thinking_enabled:
            enabled = True
            effort = settings.remotion_reasoning_effort or None
        elif (escalated or attempt > 0) and settings.remotion_retry_thinking_enabled:
            enabled = True
            effort = settings.remotion_retry_reasoning_effort or None
        else:
            enabled = False
            effort = None
        token_limit = settings.remotion_shot_max_tokens
        if enabled and getattr(llm, "provider", None) == "deepseek":
            token_limit += settings.remotion_thinking_token_budget
        return enabled, effort, token_limit

    async def _generate_with_retry(
        payload: dict,
        error_feedback: str | None = None,
        *,
        thinking_retry: bool = False,
    ):
        revision = payload.get("revision") or {}
        style_guide = style_guides[payload["style"]["id"]]
        feedback = (error_feedback or "").strip()
        last_error: Exception | None = None
        for attempt in range(3):
            enabled, effort, token_limit = _shot_thinking(
                attempt, escalated=thinking_retry
            )
            try:
                with llm_episode_scope(episode_id), llm_thinking_override(
                    enabled=enabled, reasoning_effort=effort
                ):
                    return await _generate_one(
                        llm,
                        context=context,
                        payload=payload,
                        style_guide=style_guide,
                        error_feedback=feedback,
                        instruction=str(revision.get("instruction") or ""),
                        current_code=str(revision.get("current_code") or ""),
                        max_tokens=token_limit,
                    )
            except (RemotionPolicyError, LLMTruncatedError) as exc:
                last_error = exc
                if attempt == 2:
                    break
                feedback = _retry_feedback(exc, feedback)
        if isinstance(last_error, RemotionPolicyError):
            raise last_error
        if isinstance(last_error, LLMTruncatedError):
            raise RemotionError(
                "模型输出持续超过 max_tokens（已重试 3 次）；请拆分或简化该镜头"
            ) from last_error
        raise RemotionError(str(last_error))

    def _input_hash(payload: dict) -> str:
        payload_for_hash = {
            key: value
            for key, value in payload.items()
            if key not in {"input_hash", "skip"}
        }
        return _sha_text(
            json.dumps(
                {
                    "payload": payload_for_hash,
                    "context": context,
                    "prompt_hash": prompt_hash_value,
                    "model": model,
                    "version": settings.remotion_version,
                    "image_digest": image_digest,
                },
                ensure_ascii=False,
                sort_keys=True,
            )
        )

    searched_entries: dict[str, list[dict]] = {}
    warmup_event = asyncio.Event()

    async def generate_group(items: list[dict], *, warmup: bool = False):
        results: list[tuple[dict, object | None, str | None, str | None]] = []
        previous: dict | None = None
        waited = warmup
        try:
            for index, payload in enumerate(items, start=1):
                continuity = payload.get("continuity")
                if continuity:
                    continuity["index"] = index
                    continuity["total"] = len(items)
                if previous is not None:
                    payload["previous"] = previous
                input_hash = _input_hash(payload)
                payload["input_hash"] = input_hash
                row = existing.get(payload["shot_id"])
                item = timeline_by_id[payload["shot_id"]]
                code_path = workdir / _code_path(item.shot.seq)
                if (
                    row is not None
                    and row.status == "READY"
                    and row.input_hash == input_hash
                    and code_path.is_file()
                ):
                    payload["skip"] = True
                    code = code_path.read_text(encoding="utf-8")
                    results.append((payload, None, None, code))
                    await increment_codegen_progress(episode_id, skipped=True)
                    previous = {
                        "shot_id": payload["shot_id"],
                        "summary": "cached",
                        "code": code[:6000],
                    }
                    continue
                payload["skip"] = False
                if not waited:
                    await warmup_event.wait()
                    waited = True
                async with semaphore:
                    try:
                        revision = payload.get("revision") or {}
                        revision_instruction = str(revision.get("instruction") or "")
                        has_existing = bool(payload.get("web_images"))
                        should_search = settings.remotion_web_search_enabled and (
                            not has_existing or bool(revision_instruction)
                        )
                        if should_search:
                            try:
                                with llm_episode_scope(episode_id):
                                    entries = await search_web_images_for_shot(
                                        llm,
                                        context=context,
                                        payload=payload,
                                        workdir=workdir,
                                        max_images=settings.remotion_web_search_max_images,
                                        timeout_s=settings.remotion_web_search_timeout_s,
                                        instruction=revision_instruction,
                                        existing_images=(
                                            web_index.get(payload["shot_id"])
                                            if has_existing
                                            else None
                                        ),
                                    )
                            except Exception:
                                logger.warning(
                                    "web image search failed shot=%s",
                                    payload["shot_id"],
                                    exc_info=True,
                                )
                                entries = []
                            if entries:
                                attach_web_images(payload, entries, replace=has_existing)
                                searched_entries[payload["shot_id"]] = entries
                                input_hash = _input_hash(payload)
                                payload["input_hash"] = input_hash
                        result = await _generate_with_retry(payload)
                        if continuity and (
                            continuity.get("index", 1) > 1 or payload.get("revision")
                        ):
                            issue = _check_continuity(result.code, payload)
                            if issue:
                                result = await _generate_with_retry(
                                    payload,
                                    error_feedback=issue,
                                    thinking_retry=True,
                                )
                                remaining = _check_continuity(result.code, payload)
                                if remaining:
                                    raise RemotionPolicyError(remaining)
                        results.append((payload, result, None, None))
                        await increment_codegen_progress(episode_id)
                        previous = {
                            "shot_id": payload["shot_id"],
                            "summary": result.summary,
                            "code": result.code[:6000],
                        }
                    except Exception as exc:
                        results.append((payload, None, str(exc)[:2000], None))
                        await increment_codegen_progress(episode_id, failed=True)
                    finally:
                        if warmup:
                            warmup_event.set()
        finally:
            if warmup:
                warmup_event.set()
        return results

    async def regenerate_payload(payload: dict, error_feedback: str = ""):
        async with semaphore:
            try:
                return (
                    payload,
                    await _generate_with_retry(
                        payload,
                        error_feedback=error_feedback,
                        thinking_retry=True,
                    ),
                    None,
                )
            except Exception as exc:
                return payload, None, str(exc)[:2000]

    async def cancelled() -> bool:
        return bool(cancel_check and await cancel_check())

    group_items = list(groups.values())
    gather_task = asyncio.gather(
        *(
            generate_group(items, warmup=(index == 0))
            for index, items in enumerate(group_items)
        )
    )
    watcher = (
        asyncio.create_task(_wait_cancel(episode_id, cancel_check))
        if cancel_check is not None
        else None
    )
    try:
        if watcher is not None:
            done, _ = await asyncio.wait(
                {gather_task, watcher}, return_when=asyncio.FIRST_COMPLETED
            )
            if watcher in done:
                gather_task.cancel()
                await asyncio.gather(gather_task, return_exceptions=True)
                raise TaskCancelled("remotion codegen cancelled by user")
        grouped_results = await gather_task
    finally:
        if watcher is not None:
            watcher.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await watcher

    results = [entry for group in grouped_results for entry in group]

    if await cancelled():
        raise TaskCancelled("remotion codegen cancelled by user")
    await set_codegen_phase(episode_id, "writing")
    used_web_entries: dict[str, list[dict]] = {}
    for payload, result, error, _cached_code in results:
        if payload.get("skip") or error or result is None:
            continue
        entries = searched_entries.get(payload["shot_id"])
        if entries:
            used_web_entries[payload["shot_id"]] = entries
            web_index[payload["shot_id"]] = entries
    if used_web_entries:
        await persist_web_image_assets(
            session,
            used_web_entries,
            episode_id=episode_id,
            model=model,
        )
    save_web_index(workdir, web_index)
    failures: dict[str, str] = {}
    for payload, result, error, _cached_code in results:
        if payload.get("skip"):
            continue
        item = timeline_by_id[payload["shot_id"]]
        if error or result is None:
            failures[payload["shot_id"]] = error or "empty result"
            stale_path = workdir / _code_path(item.shot.seq)
            if stale_path.is_file():
                stale_path.unlink()
            await _upsert_shot_row(
                session,
                episode_id=episode_id,
                shot_id=payload["shot_id"],
                composition_id=payload["composition_id"],
                code_hash="",
                code_path=_code_path(item.shot.seq),
                input_hash=payload["input_hash"],
                prompt_hash_value=prompt_hash_value,
                model=model,
                image_digest=image_digest,
                status="FAILED",
                error=error,
            )
            continue
        code_path = workdir / _code_path(item.shot.seq)
        code_path.write_text(result.code, encoding="utf-8")
        await _upsert_shot_row(
            session,
            episode_id=episode_id,
            shot_id=payload["shot_id"],
            composition_id=payload["composition_id"],
            code_hash=hashlib.sha256(result.code.encode("utf-8")).hexdigest(),
            code_path=_code_path(item.shot.seq),
            input_hash=payload["input_hash"],
            prompt_hash_value=prompt_hash_value,
            model=model,
            image_digest=image_digest,
            status="PENDING",
            error=None,
        )

    all_rows = list(
        await session.scalars(
            select(RemotionShot).where(RemotionShot.episode_id == episode_id)
        )
    )
    frame_counts = {item.shot.shot_id: item.frame_count for item in timeline.shots}
    subtitles_by_shot: dict[str, list[dict]] = {}
    for item in timeline.shots:
        duration_ms = item.end_ms - item.start_ms
        chunks: list[dict] = []
        for chunk in item.chunks:
            local_start = max(0, chunk.start_ms - item.start_ms)
            local_end = min(duration_ms, chunk.end_ms - item.start_ms)
            if local_end > local_start:
                chunks.append(
                    {
                        "text": chunk.text,
                        "start_ms": local_start,
                        "end_ms": local_end,
                    }
                )
        subtitles_by_shot[item.shot.shot_id] = chunks
    if await cancelled():
        raise TaskCancelled("remotion codegen cancelled by user")
    _write_root(
        workdir,
        all_rows,
        shot_by_id,
        frame_counts,
        spec,
        subtitles_by_shot,
        shot_styles,
    )

    await set_codegen_phase(episode_id, "validating")

    def _probe_feedback_by_shot(text: str) -> dict[str, str]:
        seq_to_id = {
            int(item.shot.seq): item.shot.shot_id for item in timeline.shots
        }
        grouped: dict[str, list[str]] = {}
        for match in _PROBE_ISSUE_RE.finditer(text):
            shot_id = seq_to_id.get(int(match.group(1)))
            if not shot_id:
                continue
            message = match.group(2).strip()
            if message:
                grouped.setdefault(shot_id, []).append(message)
        return {
            shot_id: "；".join(dict.fromkeys(messages))[:1800]
            for shot_id, messages in grouped.items()
        }

    async def _apply_regenerated(retry_results) -> None:
        nonlocal all_rows
        for payload, result, error in retry_results:
            item = timeline_by_id[payload["shot_id"]]
            if error or result is None:
                failures[payload["shot_id"]] = error or "empty result"
                stale_path = workdir / _code_path(item.shot.seq)
                if stale_path.is_file():
                    stale_path.unlink()
                await _upsert_shot_row(
                    session,
                    episode_id=episode_id,
                    shot_id=payload["shot_id"],
                    composition_id=payload["composition_id"],
                    code_hash="",
                    code_path=_code_path(item.shot.seq),
                    input_hash=payload["input_hash"],
                    prompt_hash_value=prompt_hash_value,
                    model=model,
                    image_digest=image_digest,
                    status="FAILED",
                    error=error,
                )
                continue
            (workdir / _code_path(item.shot.seq)).write_text(
                result.code, encoding="utf-8"
            )
            failures.pop(payload["shot_id"], None)
            await _upsert_shot_row(
                session,
                episode_id=episode_id,
                shot_id=payload["shot_id"],
                composition_id=payload["composition_id"],
                code_hash=hashlib.sha256(result.code.encode("utf-8")).hexdigest(),
                code_path=_code_path(item.shot.seq),
                input_hash=payload["input_hash"],
                prompt_hash_value=prompt_hash_value,
                model=model,
                image_digest=image_digest,
                status="PENDING",
                error=None,
            )
        all_rows = list(
            await session.scalars(
                select(RemotionShot).where(RemotionShot.episode_id == episode_id)
            )
        )
        _write_root(
            workdir,
            all_rows,
            shot_by_id,
            frame_counts,
            spec,
            subtitles_by_shot,
            shot_styles,
        )

    overall_error: str | None = None
    failed_shot_errors: dict[str, str] = {}
    for attempt in range(3):
        if await cancelled():
            raise TaskCancelled("remotion codegen cancelled by user")
        try:
            docker.validate_workdir(workdir)
        except docker.RemotionDockerError as exc:
            compile_error = str(exc)
            overall_error = compile_error
            failed_shot_errors = {}
            if attempt >= 2 or not payloads:
                break
            affected = {
                payload["shot_id"]
                for payload in payloads
                if f"shot_{timeline_by_id[payload['shot_id']].shot.seq:04d}"
                in compile_error
            }
            if not affected:
                break
            retry_payloads = [
                payload for payload in payloads if payload["shot_id"] in affected
            ]
            feedback_by_shot: dict[str, str] = {}
            for payload in retry_payloads:
                seq = timeline_by_id[payload["shot_id"]].shot.seq
                detail_lines = [
                    line.strip()
                    for line in compile_error.splitlines()
                    if f"shot_{seq:04d}" in line
                ]
                detail = "\n".join(detail_lines[:16]) or compile_error.strip()[-1200:]
                feedback_by_shot[payload["shot_id"]] = _retry_feedback(
                    RemotionError(f"编译/组件校验失败：{detail}"), ""
                )
            if await cancelled():
                raise TaskCancelled("remotion codegen cancelled by user")
            retry_results = await asyncio.gather(
                *(
                    regenerate_payload(
                        payload, feedback_by_shot.get(payload["shot_id"], "")
                    )
                    for payload in retry_payloads
                )
            )
            if await cancelled():
                raise TaskCancelled("remotion codegen cancelled by user")
            await _apply_regenerated(retry_results)
            continue

        if not settings.remotion_layout_probe_enabled:
            overall_error = None
            failed_shot_errors = {}
            break
        try:
            docker.probe_workdir(workdir, frames=settings.remotion_probe_frames)
            overall_error = None
            failed_shot_errors = {}
            break
        except docker.RemotionDockerError as exc:
            probe_text = str(exc)
            per_shot = _probe_feedback_by_shot(probe_text)
            overall_error = f"layout probe failed: {probe_text[-2500:]}"
            failed_shot_errors = {
                shot_id: f"布局探针未通过：{message}"
                for shot_id, message in per_shot.items()
            }
            if attempt >= 2 or not per_shot:
                break
            retry_payloads = [
                payload for payload in payloads if payload["shot_id"] in per_shot
            ]
            if not retry_payloads:
                break
            if await cancelled():
                raise TaskCancelled("remotion codegen cancelled by user")
            retry_results = await asyncio.gather(
                *(
                    regenerate_payload(
                        payload,
                        _retry_feedback(
                            RemotionError(
                                f"布局探针检查失败：{per_shot.get(payload['shot_id'], '')}"
                            ),
                            "",
                        ),
                    )
                    for payload in retry_payloads
                )
            )
            if await cancelled():
                raise TaskCancelled("remotion codegen cancelled by user")
            await _apply_regenerated(retry_results)

    all_rows = list(
        await session.scalars(
            select(RemotionShot).where(RemotionShot.episode_id == episode_id)
        )
    )
    if await cancelled():
        raise TaskCancelled("remotion codegen cancelled by user")
    if overall_error and failed_shot_errors:
        failures.update(failed_shot_errors)
    for row in all_rows:
        if row.status in {"PENDING", "GENERATED"}:
            if overall_error is None:
                row.status = "READY"
                row.error = None
            elif failed_shot_errors:
                if row.shot_id in failed_shot_errors:
                    row.status = "FAILED"
                    row.error = failed_shot_errors[row.shot_id]
                else:
                    row.status = "READY"
                    row.error = None
            else:
                row.status = "FAILED"
                row.error = overall_error
    await session.flush()
    _write_root(
        workdir,
        all_rows,
        shot_by_id,
        frame_counts,
        spec,
        subtitles_by_shot,
        shot_styles,
    )

    meta = _meta_from_rows(
        episode,
        all_rows,
        workdir,
        len(shots),
        style_ids=selected_style_ids,
        group_styles=effective_group_styles,
    )
    episode.remotion_meta = meta.model_dump()
    episode.current_node = None
    episode.health = "OK" if meta.enabled else "WARNING"
    episode.version += 1
    await session.flush()

    try:
        final_spec = await build_episode_render_spec(
            session,
            episode,
            char_timings_by_line=_char_timings_from_audio(episode),
        )
        episode.render_spec = final_spec.model_dump()
        await session.flush()
    except Exception:
        logger.exception(
            "failed to rebuild render spec after remotion codegen episode=%s",
            episode_id,
        )

    if overall_error and not any(row.status == "READY" for row in all_rows):
        raise RemotionError(f"Remotion validation failed: {overall_error}")
    await set_codegen_phase(episode_id, "done")
    return {"meta": meta.model_dump(), "failures": failures}


async def cancel_remotion_codegen(
    session: AsyncSession, episode_id: str
) -> tuple[Episode, NodeRun]:
    episode = await session.get(Episode, episode_id, with_for_update=True)
    if episode is None:
        raise LookupError(f"episode not found: {episode_id}")
    node = await session.scalar(
        select(NodeRun)
        .where(
            NodeRun.episode_id == episode_id,
            NodeRun.node_key == "remotion.codegen",
            NodeRun.status.in_([NodeStatus.PENDING, NodeStatus.RUNNING]),
        )
        .with_for_update()
    )
    if node is None:
        raise RemotionConflict("no running remotion codegen")
    now = datetime.now(timezone.utc)
    node.status = NodeStatus.INTERRUPTED
    node.error = "cancelled by user"
    node.finished_at = now
    node.heartbeat_at = now
    meta = dict(episode.remotion_meta or {})
    meta["cancel_requested"] = True
    meta["status"] = "ready" if meta.get("enabled") else "cancelled"
    meta["error"] = "cancelled by user"
    episode.remotion_meta = meta
    episode.current_node = None
    episode.health = "OK" if meta.get("enabled") else "WARNING"
    await session.flush()
    return episode, node


async def start_remotion_codegen(
    session: AsyncSession,
    episode_id: str,
    *,
    shot_ids: list[str] | None = None,
    auto_render: bool = False,
    instructions: dict[str, str] | None = None,
) -> tuple[Episode, NodeRun]:
    settings = get_settings()
    if not settings.remotion_enabled:
        raise RemotionRequestError("Remotion rendering is disabled")
    episode = await session.get(Episode, episode_id, with_for_update=True)
    if episode is None:
        raise LookupError(f"episode not found: {episode_id}")
    if episode.status not in {
        EpisodeStatus.READY,
        EpisodeStatus.PUBLISHED,
        EpisodeStatus.ALIGNING,
        EpisodeStatus.RENDERING,
    }:
        raise RemotionConflict(
            "episode must be ALIGNING/RENDERING/READY/PUBLISHED before codegen"
        )
    shots = list(
        await session.scalars(select(Shot).where(Shot.episode_id == episode_id))
    )
    if not shots:
        raise RemotionRequestError("episode has no shots")
    if len(shots) > settings.remotion_codegen_max_shots:
        raise RemotionRequestError(
            f"too many shots: {len(shots)} > {settings.remotion_codegen_max_shots}"
        )
    running = await session.scalar(
        select(NodeRun).where(
            NodeRun.episode_id == episode_id,
            NodeRun.node_key == "remotion.codegen",
            NodeRun.status.in_([NodeStatus.PENDING, NodeStatus.RUNNING]),
        )
    )
    if running is not None:
        raise RemotionConflict("Remotion codegen is already queued or running")

    digest = _sha_text(
        json.dumps(
            {
                "episode": episode_id,
                "version": episode.version,
                "shots": sorted(shot_ids or [shot.id for shot in shots]),
                "prompt": prompt_hash(),
                "style_ids": normalize_style_ids(episode.style_ids),
                "group_styles": resolve_group_styles(
                    shots, episode.style_ids, episode.group_styles
                ),
                "model": active_llm_model(settings),
                "nonce": uuid4().hex,
            },
            sort_keys=True,
        )
    )
    node = NodeRun(
        episode_id=episode_id,
        node_key="remotion.codegen",
        status=NodeStatus.PENDING,
        input_hash=digest,
    )
    session.add(node)
    meta = dict(episode.remotion_meta or {})
    meta.pop("cancel_requested", None)
    meta["status"] = "generating"
    meta["error"] = None
    episode.remotion_meta = meta
    episode.current_node = "remotion.generate"
    episode.health = "OK"
    await session.flush()
    await enqueue_outbox(
        session,
        "remotion.generate",
        {
            "episode_id": episode_id,
            "node_run_id": node.id,
            "shot_ids": shot_ids,
            "auto_render": auto_render,
            "instructions": instructions or None,
        },
        episode_id=episode_id,
    )
    return episode, node


async def start_remotion_revision(
    session: AsyncSession,
    episode_id: str,
    shot_id: str,
    instruction: str,
    *,
    auto_render: bool = True,
) -> tuple[Episode, NodeRun]:
    """Revise one existing shot from a user instruction, then rerender."""
    episode = await session.get(Episode, episode_id)
    if episode is None:
        raise LookupError(f"episode not found: {episode_id}")
    shot = await session.get(Shot, shot_id)
    if shot is None or shot.episode_id != episode_id:
        raise LookupError(f"shot not found: {shot_id}")
    row = await session.scalar(
        select(RemotionShot).where(
            RemotionShot.episode_id == episode_id,
            RemotionShot.shot_id == shot_id,
        )
    )
    if row is None or row.status != "READY":
        raise RemotionRequestError(
            "该镜头还没有可修改的 Remotion 代码，请先生成 Remotion 代码"
        )
    text = instruction.strip()
    if not text:
        raise RemotionRequestError("修改说明不能为空")
    return await start_remotion_codegen(
        session,
        episode_id,
        shot_ids=[shot_id],
        auto_render=auto_render,
        instructions={shot_id: text},
    )
