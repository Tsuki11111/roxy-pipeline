"""视频风格选择接口：风格列表多选 + 分镜组固定风格。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.remotion.service import (
    RemotionConflict,
    RemotionRequestError,
    start_remotion_codegen,
)
from app.agents.remotion.styles import (
    get_style,
    group_key_for_shot,
    normalize_style_ids,
    ordered_style_groups,
    resolve_group_styles,
)
from app.db.session import get_session
from app.models.core import Episode, EpisodeStatus, RemotionShot, Shot
from app.schemas.core import (
    EpisodeGroupStyleRequest,
    EpisodeGroupStylesRequest,
    EpisodeRead,
    EpisodeStyleRequest,
    EpisodeStyleStateRead,
    StyleGroupRead,
)

router = APIRouter(prefix="/api/v1/episodes", tags=["episodes"])

STYLE_LOCKED_STATUSES = {
    EpisodeStatus.DRAFT,
    EpisodeStatus.TOPIC_CONFIRMED,
    EpisodeStatus.SCRIPTING,
    EpisodeStatus.SCRIPT_REVIEW,
    EpisodeStatus.CANCELLED,
}
CODEGEN_ELIGIBLE_STATUSES = {
    EpisodeStatus.ALIGNING,
    EpisodeStatus.RENDERING,
    EpisodeStatus.READY,
    EpisodeStatus.PUBLISHED,
}


def _validate_style_ids(raw_ids: list[str]) -> list[str]:
    normalized: list[str] = []
    for raw in raw_ids:
        style = get_style(raw)
        if style is None or not style.public:
            raise HTTPException(status_code=400, detail=f"unknown video style: {raw}")
        if style.id not in normalized:
            normalized.append(style.id)
    return normalized


async def _load_shots(session: AsyncSession, episode_id: str) -> list[Shot]:
    return list(
        await session.scalars(
            select(Shot).where(Shot.episode_id == episode_id).order_by(Shot.seq)
        )
    )


async def _has_code(session: AsyncSession, episode: Episode) -> bool:
    return bool((episode.remotion_meta or {}).get("shots")) or (
        await session.scalar(
            select(RemotionShot.id)
            .where(RemotionShot.episode_id == episode.id)
            .limit(1)
        )
        is not None
    )


async def _regenerate_shots(
    session: AsyncSession,
    episode: Episode,
    *,
    shot_ids: list[str],
    has_code: bool,
) -> None:
    if not has_code or not shot_ids:
        return
    if episode.status in CODEGEN_ELIGIBLE_STATUSES:
        try:
            await start_remotion_codegen(
                session, episode.id, shot_ids=shot_ids, auto_render=True
            )
        except (RemotionConflict, RemotionRequestError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return
    meta = dict(episode.remotion_meta or {})
    meta["enabled"] = False
    meta["status"] = "stale"
    meta["error"] = None
    episode.remotion_meta = meta


@router.get("/{episode_id}/style", response_model=EpisodeStyleStateRead)
async def get_episode_style(
    episode_id: str,
    session: AsyncSession = Depends(get_session),
) -> EpisodeStyleStateRead:
    episode = await session.get(Episode, episode_id)
    if episode is None:
        raise HTTPException(status_code=404, detail="episode not found")
    shots = await _load_shots(session, episode_id)
    selected = normalize_style_ids(episode.style_ids)
    groups = ordered_style_groups(shots, selected, episode.group_styles)
    return EpisodeStyleStateRead(
        episode_id=episode.id,
        style_ids=selected,
        groups=[StyleGroupRead(**group) for group in groups],
    )


@router.put("/{episode_id}/style", response_model=EpisodeRead)
async def update_episode_style(
    episode_id: str,
    payload: EpisodeStyleRequest,
    session: AsyncSession = Depends(get_session),
) -> Episode:
    episode = await session.get(Episode, episode_id, with_for_update=True)
    if episode is None:
        raise HTTPException(status_code=404, detail="episode not found")
    new_style_ids = _validate_style_ids(payload.style_ids)
    if episode.status in STYLE_LOCKED_STATUSES:
        raise HTTPException(
            status_code=409,
            detail="确认脚本后才能选择视频风格",
        )
    current_style_ids = normalize_style_ids(episode.style_ids)
    if new_style_ids == current_style_ids:
        return episode
    if episode.current_node:
        raise HTTPException(
            status_code=409,
            detail="当前有任务在执行，请等待任务完成或取消后再切换风格",
        )

    shots = await _load_shots(session, episode_id)
    old_groups = resolve_group_styles(shots, current_style_ids, episode.group_styles)
    saved_groups = {
        key: value
        for key, value in (episode.group_styles or {}).items()
        if value in new_style_ids
    }
    if current_style_ids:
        # 风格列表只改变可选范围：保留各组原来的生效风格，避免增删列表悄悄改掉分镜组风格。
        for key, value in old_groups.items():
            if key not in saved_groups and value in new_style_ids:
                saved_groups[key] = value

    episode.style_ids = new_style_ids
    episode.group_styles = saved_groups
    episode.version += 1
    await session.commit()
    await session.refresh(episode)
    return episode


async def _save_group_styles(
    session: AsyncSession,
    episode: Episode,
    updates: dict[str, str],
) -> Episode:
    if episode.status in STYLE_LOCKED_STATUSES:
        raise HTTPException(
            status_code=409,
            detail="确认脚本后才能选择视频风格",
        )
    if episode.current_node:
        raise HTTPException(
            status_code=409,
            detail="当前有任务在执行，请等待任务完成或取消后再切换风格",
        )
    selected = normalize_style_ids(episode.style_ids)
    for style_id in updates.values():
        style = get_style(style_id)
        if style is None or not style.public:
            raise HTTPException(
                status_code=400, detail=f"unknown video style: {style_id}"
            )
        if style.id not in selected:
            raise HTTPException(
                status_code=400, detail="请先把该风格加入视频风格列表"
            )

    shots = await _load_shots(session, episode.id)
    groups = ordered_style_groups(shots, selected, episode.group_styles)
    known_keys = {group["key"] for group in groups}
    for group_key in updates:
        if group_key not in known_keys:
            raise HTTPException(status_code=404, detail="分镜组不存在")

    meta = episode.remotion_meta or {}
    rendered_groups = meta.get("group_styles")
    baseline = (
        dict(rendered_groups)
        if isinstance(rendered_groups, dict) and rendered_groups
        else resolve_group_styles(shots, selected, episode.group_styles)
    )
    updated_map = dict(episode.group_styles or {})
    updated_map.update(updates)
    episode.group_styles = updated_map
    episode.version += 1
    await session.flush()

    new_groups = resolve_group_styles(shots, selected, updated_map)
    changed_groups = {
        key
        for key in new_groups.keys() | baseline.keys()
        if new_groups.get(key) != baseline.get(key)
    }
    changed_shot_ids = [
        shot.id for shot in shots if group_key_for_shot(shot) in changed_groups
    ]
    if changed_shot_ids:
        await _regenerate_shots(
            session,
            episode,
            shot_ids=changed_shot_ids,
            has_code=await _has_code(session, episode),
        )
    await session.commit()
    await session.refresh(episode)
    return episode


@router.put("/{episode_id}/style/group", response_model=EpisodeRead)
async def update_group_style(
    episode_id: str,
    payload: EpisodeGroupStyleRequest,
    session: AsyncSession = Depends(get_session),
) -> Episode:
    episode = await session.get(Episode, episode_id, with_for_update=True)
    if episode is None:
        raise HTTPException(status_code=404, detail="episode not found")
    return await _save_group_styles(
        session, episode, {payload.group_key: payload.style_id}
    )


@router.put("/{episode_id}/style/groups", response_model=EpisodeRead)
async def update_group_styles(
    episode_id: str,
    payload: EpisodeGroupStylesRequest,
    session: AsyncSession = Depends(get_session),
) -> Episode:
    episode = await session.get(Episode, episode_id, with_for_update=True)
    if episode is None:
        raise HTTPException(status_code=404, detail="episode not found")
    return await _save_group_styles(session, episode, payload.group_styles)
