"""失败/中断任务的续跑。"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.storyboard.service import start_storyboard
from app.core.config import get_settings
from app.voice.align_service import start_align
from app.voice.service import start_voice
from app.models.core import (
    Episode,
    EpisodeStatus,
    NodeRun,
    NodeStatus,
    ScriptLine,
    Shot,
)
from app.render.service import start_render
from app.workflow.state_machine import reopen_cancelled_episode


class ResumeConflict(Exception):
    pass


async def _infer_cancelled_stage(
    session: AsyncSession, episode: Episode
) -> EpisodeStatus | None:
    latest = await session.scalar(
        select(NodeRun)
        .where(
            NodeRun.episode_id == episode.id,
            NodeRun.started_at.is_not(None),
        )
        .order_by(NodeRun.started_at.desc())
        .limit(1)
    )
    latest_key = latest.node_key if latest is not None else None
    audio_meta = episode.audio_meta or {}
    if audio_meta.get("lines"):
        if (
            episode.output_path
            and Path(episode.output_path).is_file()
            and episode.render_spec
        ):
            return EpisodeStatus.READY
        if latest_key == "align.episode":
            return EpisodeStatus.ALIGNING
        return EpisodeStatus.RENDERING
    shot_id = await session.scalar(
        select(Shot.id).where(Shot.episode_id == episode.id).limit(1)
    )
    storyboard_meta = episode.storyboard_meta or {}
    if (
        shot_id is not None
        or storyboard_meta.get("generated_at")
        or storyboard_meta.get("shot_count")
    ):
        if (
            latest is not None
            and latest.node_key == "storyboard.generate"
            and latest.status != NodeStatus.SUCCESS
        ):
            return EpisodeStatus.STORYBOARDING
        return EpisodeStatus.VOICING
    line_id = await session.scalar(
        select(ScriptLine.id).where(ScriptLine.episode_id == episode.id).limit(1)
    )
    if line_id is not None and latest_key == "storyboard.generate":
        return EpisodeStatus.STORYBOARDING
    return None


async def _resume_cancelled(
    session: AsyncSession, episode: Episode
) -> tuple[Episode, object]:
    target: EpisodeStatus | None = None
    if episode.cancelled_from:
        if episode.cancelled_from == "QC":
            target = EpisodeStatus.READY
        else:
            try:
                candidate = EpisodeStatus(episode.cancelled_from)
            except ValueError:
                candidate = None
            if candidate in {
                EpisodeStatus.STORYBOARDING,
                EpisodeStatus.VOICING,
                EpisodeStatus.ALIGNING,
                EpisodeStatus.RENDERING,
                EpisodeStatus.READY,
            }:
                target = candidate
    if target is None:
        target = await _infer_cancelled_stage(session, episode)
    if target is None:
        raise ResumeConflict(
            "cancelled episode has no resumable stage; start the next stage manually"
        )

    episode_id = episode.id
    failed = episode.health == "FAILED"
    await reopen_cancelled_episode(session, episode_id, target)

    if target == EpisodeStatus.READY:
        episode = await session.get(Episode, episode_id)
        episode.current_node = None
        episode.health = "OK"
        await session.flush()
        return episode, SimpleNamespace(node_key="episode.ready", id=episode.id)
    if target == EpisodeStatus.STORYBOARDING:
        return await start_storyboard(session, episode_id)
    if target == EpisodeStatus.VOICING:
        return await start_voice(session, episode_id, retry=failed)
    if target == EpisodeStatus.ALIGNING:
        return await start_align(session, episode_id, retry=failed)
    if target == EpisodeStatus.RENDERING:
        settings = get_settings()
        remotion_meta = episode.remotion_meta or {}
        if (
            settings.remotion_enabled
            and settings.remotion_auto_codegen
            and not remotion_meta.get("enabled")
        ):
            from app.agents.remotion.service import start_remotion_codegen

            return await start_remotion_codegen(
                session, episode_id, auto_render=True
            )
        return await start_render(session, episode_id)
    return await start_render(session, episode_id)


async def resume_episode(
    session: AsyncSession,
    episode_id: str,
) -> tuple[Episode, object]:
    episode = await session.get(Episode, episode_id, with_for_update=True)
    if episode is None:
        raise LookupError(f"episode not found: {episode_id}")
    if episode.status == EpisodeStatus.CANCELLED:
        return await _resume_cancelled(session, episode)
    if episode.status == EpisodeStatus.VOICING:
        return await start_voice(
            session, episode_id, retry=episode.health == "FAILED"
        )
    if episode.status == EpisodeStatus.ALIGNING:
        return await start_align(
            session, episode_id, retry=episode.health == "FAILED"
        )
    if episode.status == EpisodeStatus.RENDERING:
        return await start_render(session, episode_id)
    raise ResumeConflict(
        f"episode status {episode.status.value} has no generic resume; "
        "use the stage-specific retry endpoint"
    )
