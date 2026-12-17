"""每镜头 Remotion TSX 生成、校验与持久化。"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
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
    load_prompt,
    load_skill,
    load_style_guide,
    load_system_prompt,
    prompt_hash,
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
from app.core.config import get_settings
from app.models.core import (
    Episode,
    EpisodeStatus,
    NodeRun,
    NodeStatus,
    RemotionShot,
    ScriptLine,
    Series,
    Shot,
)
from app.providers.llm import LLMTruncatedError, build_llm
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

CARD_VARIANTS = ["note", "quote", "index", "letter", "sticky", "specimen"]
CARD_TONES = ["cream", "sand", "peach", "sage"]
CARD_TRANSITIONS = ["slide", "zoom", "flip", "drop", "reveal", "push"]
# 约 1/3 的镜头做纯演示，不给卡片。
CARD_PATTERN = [True, True, False, True, False]


def _card_style(seq: int) -> dict[str, str] | None:
    index = max(0, seq - 1)
    if not CARD_PATTERN[index % len(CARD_PATTERN)]:
        return None
    return {
        "variant": CARD_VARIANTS[index % len(CARD_VARIANTS)],
        "tone": CARD_TONES[index % len(CARD_TONES)],
        "transition": CARD_TRANSITIONS[index % len(CARD_TRANSITIONS)],
    }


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
                    "角色 zIndex 不能超过 5；卡片必须盖在角色上方，"
                    "否则会遮挡卡片文字。"
                )
        for value in re.findall(r"zIndex\s*:\s*(-?\d+)", block):
            if int(value) > 5:
                raise RemotionPolicyError(
                    "角色 style.zIndex 不能超过 5；卡片必须盖在角色上方。"
                )
    card_blocks = re.findall(r"<PaperCard\b[\s\S]*?/>", code)
    for block in card_blocks:
        for value in re.findall(r"zIndex=\{(-?\d+)\}", block):
            if int(value) < 8:
                raise RemotionPolicyError(
                    "PaperCard zIndex 不能低于 8；卡片必须盖在角色上方。"
                )
        for value in re.findall(r"zIndex\s*:\s*(-?\d+)", block):
            if int(value) < 8:
                raise RemotionPolicyError(
                    "PaperCard style.zIndex 不能低于 8；卡片必须盖在角色上方。"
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
            return f"内容 x={x} 进入角色区域；角色在左时所有卡片/图示必须 x ≥ 840"
        if side == "right" and right is not None and right > 1080:
            return (
                f"内容右边界 {right} 进入角色区域；"
                "角色在右时所有卡片/图示右边界必须 ≤ 1080"
            )
        if side == "right" and right is None and x > 1080:
            return f"内容 x={x} 进入角色区域；角色在右时必须 x ≤ 1080"
        if side == "center":
            overlaps = (
                (right is not None and x < 1300 and right > 620)
                or (right is None and 620 <= x <= 1300)
            )
            if overlaps:
                return (
                    f"内容 x={x}–{right} 与中间角色重叠；"
                    "角色居中时卡片/图示必须放在左侧 x ≤ 600 或右侧 x ≥ 1320"
                )
        return None

    card_blocks = re.findall(r"<PaperCard\b([\s\S]*?)/>", code)
    for attrs in card_blocks:
        left = numeric(attrs, "left")
        width = numeric(attrs, "width")
        issue = violation(left if left is not None else 120, width or 1040)
        if issue:
            raise RemotionPolicyError(issue + "；角色与卡片不得有任何交集。")

    def inside_svg(position: int) -> bool:
        prefix = code[:position]
        return len(re.findall(r"<svg\b", prefix)) > len(re.findall(r"</svg>", prefix))

    for match in re.finditer(r"<([A-Z][A-Za-z0-9]*)\b([^>]*?)/?>", code):
        tag, attrs = match.group(1), match.group(2)
        if tag in {"Character", "Stage", "Sequence", "PaperCard", "AbsoluteFill"}:
            continue
        if inside_svg(match.start()):
            continue
        x = numeric(attrs, "x")
        if x is None:
            x = numeric(attrs, "left")
        issue = violation(x, numeric(attrs, "width"))
        if issue:
            raise RemotionPolicyError(issue + "；角色与卡片不得有任何交集。")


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


def _prepare_workdir(episode_id: str) -> Path:
    workdir = docker.workdir_for(episode_id)
    workdir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(TEMPLATE_DIR, workdir, dirs_exist_ok=True)
    (workdir / "public" / "assets").mkdir(parents=True, exist_ok=True)
    (workdir / "out").mkdir(parents=True, exist_ok=True)
    (workdir / "src" / "shots").mkdir(parents=True, exist_ok=True)
    return workdir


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
        "previous_tail": previous_tail,
        "card_style": _card_style(shot.seq),
        "continuity": continuity,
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
) -> ShotCodeOutput:
    prompt = load_prompt(
        "generate_shot.md",
        title=context["title"],
        topic=context["topic"],
        summary=context["summary"],
        outline=context["outline"],
        shot_json=json.dumps(payload, ensure_ascii=False, indent=2),
        assets_json=json.dumps(payload["assets"], ensure_ascii=False, indent=2),
        previous_tail=payload["previous_tail"] or "无",
        error_feedback=error_feedback or "无",
        component_name=payload["component_name"],
        style_guide=style_guide or "（未指定，按默认 Claude 暖纸风格）",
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
        max_tokens=16384,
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
            "不要使用 Card 组件；画面文字统一改用 PaperCard（皮肤由当前视频风格自动决定）。"
        )
    if _CAPTION_RE.search(code):
        raise RemotionPolicyError(
            "不要使用 Caption；画面文字统一改用 PaperCard（皮肤由当前视频风格自动决定）。"
        )
    if _LABEL_RE.search(code):
        raise RemotionPolicyError(
            "不要使用 Label 关键词标签；画面文字统一改用 PaperCard 长段纸卡。"
        )
    if _BOARD_RE.search(code):
        raise RemotionPolicyError(
            "不要使用 Board 黑板卡；画面文字统一改用 PaperCard（皮肤由当前视频风格自动决定）。"
        )
    if _TERMINAL_RE.search(code):
        raise RemotionPolicyError(
            "不要使用 TerminalCard；画面文字统一改用 PaperCard"
            "（note/quote/index/letter/sticky/specimen，皮肤由当前视频风格自动决定）。"
        )
    _check_character_motion(code, payload)
    _check_layering(code)
    _check_layout(code, payload)
    style = payload.get("card_style")
    if style is None:
        if "components/PaperCard" in code:
            raise RemotionPolicyError(
                "本镜头的 card_style 为 null：不要使用 PaperCard，"
                "把这一镜做成纯图形/动画演示，不要放卡片。"
            )
        return result.model_copy(update={"code": code})
    if "components/PaperCard" in code:
        variants = re.findall(r"variant\s*=\s*['\"]([a-z]+)['\"]", code)
        tones = re.findall(r"tone\s*=\s*['\"]([a-z]+)['\"]", code)
        if not variants:
            variants = ["note"]
        if not tones:
            tones = ["cream"]
        required_variant = style.get("variant")
        required_tone = style.get("tone")
        if required_variant and required_variant not in variants:
            raise RemotionPolicyError(
                f"本镜头卡片必须使用 variant=\"{required_variant}\""
                f"（可用：{', '.join(variants)}）；请按 card_style 实现。"
            )
        if required_tone and required_tone not in tones:
            raise RemotionPolicyError(
                f"本镜头卡片必须使用 tone=\"{required_tone}\""
                f"（当前：{', '.join(tones)}）；请按 card_style 实现。"
            )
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
    ready = [row for row in rows if (workdir / row.code_path).is_file()]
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
        model=settings.deepseek_model,
        skill_hash=hashlib.sha256(load_skill().encode("utf-8")).hexdigest(),
        prompt_hash=prompt_hash(),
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

    series = await session.get(Series, episode.series_id)
    if series is None:
        raise RemotionError("series not found")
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
    model = settings.deepseek_model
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

    payloads: list[dict] = []
    previous_tail = ""
    for item in timeline.shots:
        style_id = shot_styles.get(item.shot.shot_id, DEFAULT_STYLE_ID)
        payload = _shot_payload(
            item,
            spec=spec,
            mapped=mapped,
            checksums=checksums,
            previous_tail=previous_tail,
            style=effective_style(style_id),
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

    llm = build_llm()
    semaphore = asyncio.Semaphore(max(1, settings.remotion_codegen_concurrency))

    def _retry_feedback(error: Exception, previous: str) -> str:
        message = str(error).strip() or error.__class__.__name__
        parts: list[str] = []
        if previous:
            parts.append(previous)
        if isinstance(error, LLMTruncatedError):
            parts.append(
                "上一次输出超过 max_tokens 被截断。请严格精简：单镜头 TSX 代码"
                "≤7000 字符 / 180 行，删除重复图形、冗长数组和多余样式，"
                "只保留必要元素；只输出一个合法 JSON 对象，不要解释。"
            )
        else:
            if any(
                token in message
                for token in ("进入角色区域", "与中间角色重叠", "右边界")
            ):
                parts.append(
                    "请调整布局：角色在左时所有卡片和图示组件必须整体放在 "
                    "x ≥ 840 的安全区（建议统一 x=900 / left={900}，宽度 ≤ 900），"
                    "不要出现 x={0} 或 left={0}；角色在右时右边界 ≤ 1080；"
                    "角色居中时放在左侧 x ≤ 600 或右侧 x ≥ 1320。"
                )
            parts.append(f"请修正以下问题并输出完整可运行的 TSX：{message}")
        return "\n".join(parts)

    async def _generate_with_retry(payload: dict, error_feedback: str | None = None):
        revision = payload.get("revision") or {}
        style_guide = style_guides[payload["style"]["id"]]
        feedback = (error_feedback or "").strip()
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                return await _generate_one(
                    llm,
                    context=context,
                    payload=payload,
                    style_guide=style_guide,
                    error_feedback=feedback,
                    instruction=str(revision.get("instruction") or ""),
                    current_code=str(revision.get("current_code") or ""),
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
                                    payload, error_feedback=issue
                                )
                                remaining = _check_continuity(result.code, payload)
                                if remaining:
                                    raise RemotionPolicyError(remaining)
                        results.append((payload, result, None, None))
                        previous = {
                            "shot_id": payload["shot_id"],
                            "summary": result.summary,
                            "code": result.code[:6000],
                        }
                    except Exception as exc:
                        results.append((payload, None, str(exc)[:2000], None))
                    finally:
                        if warmup:
                            warmup_event.set()
        finally:
            if warmup:
                warmup_event.set()
        return results

    async def regenerate_payload(payload: dict):
        async with semaphore:
            try:
                return payload, await _generate_with_retry(payload), None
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

    validation_error = None
    for attempt in range(2):
        if await cancelled():
            raise TaskCancelled("remotion codegen cancelled by user")
        try:
            docker.validate_workdir(workdir)
            validation_error = None
            break
        except docker.RemotionDockerError as exc:
            validation_error = str(exc)
            if attempt != 0 or not payloads:
                break
            affected = {
                payload["shot_id"]
                for payload in payloads
                if f"shot_{timeline_by_id[payload['shot_id']].shot.seq:04d}"
                in validation_error
            } or {payload["shot_id"] for payload in payloads}
            retry_payloads = [
                payload for payload in payloads if payload["shot_id"] in affected
            ]
            if await cancelled():
                raise TaskCancelled("remotion codegen cancelled by user")
            retry_results = await asyncio.gather(
                *(regenerate_payload(payload) for payload in retry_payloads)
            )
            if await cancelled():
                raise TaskCancelled("remotion codegen cancelled by user")
            for payload, result, error in retry_results:
                item = timeline_by_id[payload["shot_id"]]
                if error or result is None:
                    failures[payload["shot_id"]] = error or "empty result"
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

    all_rows = list(
        await session.scalars(
            select(RemotionShot).where(RemotionShot.episode_id == episode_id)
        )
    )
    if await cancelled():
        raise TaskCancelled("remotion codegen cancelled by user")
    for row in all_rows:
        if row.status in {"PENDING", "GENERATED"}:
            row.status = "READY" if validation_error is None else "FAILED"
            row.error = validation_error
    await session.flush()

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

    if validation_error and not any(row.status == "READY" for row in all_rows):
        raise RemotionError(f"Remotion validation failed: {validation_error}")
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
                "model": settings.deepseek_model,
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
