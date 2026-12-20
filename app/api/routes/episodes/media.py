"""配音、对齐、素材生成与背景音乐动作。"""

from __future__ import annotations

import base64

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.asset.service import AssetAgentError, generate_assets_for_episode
from app.db.session import get_session
from app.media.bgm import (
    BGM_DEFAULT_VOLUME,
    BGM_MIN_CLIP_MS,
    BGM_MEDIA_TYPES,
    delete_bgm_file,
    is_within_bgm_root,
    resolve_bgm_path,
    save_bgm_file,
)
from app.models.core import Episode, EpisodeStatus, LineAudio, ScriptLine, Shot
from app.providers.imagegen import ImageGenError
from app.providers.llm import LLMError
from app.schemas.core import (
    AssetAgentItem,
    AssetGenerateResponse,
    AssetRead,
    EpisodeActionAccepted,
    EpisodeAssetGenerateRequest,
    EpisodeAudioRead,
    EpisodeBgmRead,
    EpisodeBgmUpdate,
    EpisodeBgmUploadRequest,
    LineAudioRead,
)
from app.voice.align_service import AlignConflict, AlignRequestError, start_align
from app.voice.service import VoiceConflict, VoiceRequestError, start_voice

router = APIRouter(prefix="/api/v1/episodes", tags=["episodes"])

async def _voice_action(
    session: AsyncSession,
    episode_id: str,
    *,
    retry: bool = False,
) -> EpisodeActionAccepted:
    try:
        episode, node = await start_voice(session, episode_id, retry=retry)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except VoiceConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except VoiceRequestError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    await session.commit()
    await session.refresh(episode)
    return EpisodeActionAccepted(
        episode_id=episode.id,
        status=episode.status,
        node_key=node.node_key,
        operation_id=node.id,
    )


@router.post(
    "/{episode_id}/actions/generate-assets",
    response_model=AssetGenerateResponse,
)
async def generate_episode_assets(
    episode_id: str,
    payload: EpisodeAssetGenerateRequest,
    session: AsyncSession = Depends(get_session),
) -> AssetGenerateResponse:
    try:
        result = await generate_assets_for_episode(
            session,
            episode_id,
            asset_type=payload.asset_type,
            count=payload.count,
            auto_approve=payload.auto_approve,
            force=payload.force,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AssetAgentError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (ImageGenError, LLMError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    await session.commit()
    return AssetGenerateResponse(
        text=result["text"],
        episode_id=result.get("episode_id"),
        plans=result["plans"],
        items=[
            AssetAgentItem(
                status=item["status"],
                asset=AssetRead.model_validate(item["asset"]),
            )
            for item in result["items"]
        ],
    )


@router.post(
    "/{episode_id}/actions/voice",
    response_model=EpisodeActionAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def voice_episode_action(
    episode_id: str,
    session: AsyncSession = Depends(get_session),
) -> EpisodeActionAccepted:
    return await _voice_action(session, episode_id)


@router.post(
    "/{episode_id}/actions/retry-voice",
    response_model=EpisodeActionAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def retry_voice(
    episode_id: str,
    session: AsyncSession = Depends(get_session),
) -> EpisodeActionAccepted:
    return await _voice_action(session, episode_id, retry=True)


async def _align_action(
    session: AsyncSession,
    episode_id: str,
    *,
    retry: bool = False,
) -> EpisodeActionAccepted:
    try:
        episode, node = await start_align(session, episode_id, retry=retry)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AlignConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except AlignRequestError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    await session.commit()
    await session.refresh(episode)
    return EpisodeActionAccepted(
        episode_id=episode.id,
        status=episode.status,
        node_key=node.node_key,
        operation_id=node.id,
    )


@router.post(
    "/{episode_id}/actions/align",
    response_model=EpisodeActionAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def align_episode_action(
    episode_id: str,
    session: AsyncSession = Depends(get_session),
) -> EpisodeActionAccepted:
    return await _align_action(session, episode_id)


@router.post(
    "/{episode_id}/actions/retry-align",
    response_model=EpisodeActionAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def retry_align(
    episode_id: str,
    session: AsyncSession = Depends(get_session),
) -> EpisodeActionAccepted:
    return await _align_action(session, episode_id, retry=True)


@router.get("/{episode_id}/audio", response_model=EpisodeAudioRead)
async def get_episode_audio(
    episode_id: str,
    session: AsyncSession = Depends(get_session),
) -> EpisodeAudioRead:
    episode = await session.get(Episode, episode_id)
    if episode is None:
        raise HTTPException(status_code=404, detail="episode not found")
    rows = await session.execute(
        select(LineAudio, ScriptLine.seq)
        .join(ScriptLine, LineAudio.script_line_id == ScriptLine.id)
        .where(LineAudio.episode_id == episode_id)
        .order_by(ScriptLine.seq)
    )
    lines = [
        LineAudioRead.model_validate(audio).model_copy(update={"seq": seq})
        for audio, seq in rows.all()
    ]
    return EpisodeAudioRead(
        episode_id=episode.id,
        status=episode.status,
        audio_path=episode.audio_path,
        meta=episode.audio_meta,
        lines=lines,
    )


# ---------------------------------------------------------------------------
# 背景音乐：上传、裁剪配置、试听与移除
# ---------------------------------------------------------------------------


def _ensure_bgm_editable(episode: Episode) -> None:
    editable = episode.status in {EpisodeStatus.READY, EpisodeStatus.PUBLISHED} or (
        episode.status == EpisodeStatus.RENDERING and episode.current_node is None
    )
    if not editable:
        raise HTTPException(
            status_code=409,
            detail="episode is not editable now; wait until rendering finishes",
        )


async def _episode_total_ms(session: AsyncSession, episode_id: str) -> int:
    value = await session.scalar(
        select(func.coalesce(func.sum(Shot.duration_ms), 0)).where(
            Shot.episode_id == episode_id
        )
    )
    return int(value or 0)


def _validate_bgm_window(
    payload: EpisodeBgmUpdate,
    *,
    duration_ms: int,
    total_ms: int,
) -> int:
    source_in = payload.source_in_ms
    source_out = payload.source_out_ms
    min_clip = min(BGM_MIN_CLIP_MS, duration_ms)
    if total_ms > 0:
        min_clip = min(min_clip, total_ms)
    if source_in + min_clip > duration_ms:
        raise ValueError("裁剪起点超出音频范围")
    if source_out > duration_ms:
        raise ValueError("裁剪终点超出音频时长")
    clip_ms = source_out - source_in
    if clip_ms < min_clip:
        raise ValueError(f"裁剪区间至少需要 {min_clip / 1000:.1f} 秒")
    if total_ms > 0 and payload.timeline_start_ms + clip_ms > total_ms:
        raise ValueError("背景音乐超出视频时长")
    return clip_ms


@router.post(
    "/{episode_id}/bgm",
    response_model=EpisodeBgmRead,
    status_code=status.HTTP_201_CREATED,
)
async def upload_episode_bgm(
    episode_id: str,
    payload: EpisodeBgmUploadRequest,
    session: AsyncSession = Depends(get_session),
) -> EpisodeBgmRead:
    episode = await session.get(Episode, episode_id, with_for_update=True)
    if episode is None:
        raise HTTPException(status_code=404, detail="episode not found")
    _ensure_bgm_editable(episode)

    raw = payload.data_base64.split(",", 1)[-1]
    try:
        data = base64.b64decode(raw, validate=True)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="invalid base64 audio") from exc
    try:
        stored = save_bgm_file(episode_id, payload.filename, data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    total_ms = await _episode_total_ms(session, episode_id)
    duration_ms = int(stored["duration_ms"])
    clip_ms = min(duration_ms, total_ms) if total_ms > 0 else duration_ms
    old_path = (
        episode.bgm.get("path") if isinstance(episode.bgm, dict) else None
    )
    episode.bgm = {
        "filename": stored["filename"],
        "path": stored["path"],
        "mime": stored["mime"],
        "duration_ms": duration_ms,
        "timeline_start_ms": 0,
        "source_in_ms": 0,
        "source_out_ms": clip_ms,
        "volume": BGM_DEFAULT_VOLUME,
    }
    try:
        await session.commit()
    except Exception:
        await session.rollback()
        delete_bgm_file(stored["path"])
        raise
    await session.refresh(episode)
    if old_path and old_path != stored["path"]:
        delete_bgm_file(old_path)
    return EpisodeBgmRead.model_validate(episode.bgm)


@router.put("/{episode_id}/bgm", response_model=EpisodeBgmRead)
async def update_episode_bgm(
    episode_id: str,
    payload: EpisodeBgmUpdate,
    session: AsyncSession = Depends(get_session),
) -> EpisodeBgmRead:
    episode = await session.get(Episode, episode_id, with_for_update=True)
    if episode is None:
        raise HTTPException(status_code=404, detail="episode not found")
    _ensure_bgm_editable(episode)
    if not isinstance(episode.bgm, dict) or not episode.bgm.get("path"):
        raise HTTPException(status_code=404, detail="episode has no background music")

    duration_ms = int(episode.bgm.get("duration_ms") or 0)
    total_ms = await _episode_total_ms(session, episode_id)
    try:
        _validate_bgm_window(payload, duration_ms=duration_ms, total_ms=total_ms)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    episode.bgm = {
        **episode.bgm,
        "timeline_start_ms": payload.timeline_start_ms,
        "source_in_ms": payload.source_in_ms,
        "source_out_ms": payload.source_out_ms,
        "volume": round(payload.volume, 4),
    }
    await session.commit()
    await session.refresh(episode)
    return EpisodeBgmRead.model_validate(episode.bgm)


@router.delete("/{episode_id}/bgm", status_code=status.HTTP_204_NO_CONTENT)
async def delete_episode_bgm(
    episode_id: str,
    session: AsyncSession = Depends(get_session),
) -> Response:
    episode = await session.get(Episode, episode_id, with_for_update=True)
    if episode is None:
        raise HTTPException(status_code=404, detail="episode not found")
    _ensure_bgm_editable(episode)
    stored = (
        episode.bgm.get("path") if isinstance(episode.bgm, dict) else None
    )
    episode.bgm = None
    await session.commit()
    delete_bgm_file(stored)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{episode_id}/bgm/audio")
async def get_episode_bgm_audio(
    episode_id: str,
    session: AsyncSession = Depends(get_session),
) -> FileResponse:
    episode = await session.get(Episode, episode_id)
    if episode is None or not isinstance(episode.bgm, dict):
        raise HTTPException(status_code=404, detail="background music not found")
    stored = str(episode.bgm.get("path") or "")
    if not stored:
        raise HTTPException(status_code=404, detail="background music not found")
    path = resolve_bgm_path(stored)
    if not path.is_file() or not is_within_bgm_root(path):
        raise HTTPException(status_code=404, detail="background music not found")
    media_type = (
        str(episode.bgm.get("mime") or "")
        or BGM_MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream")
    )
    return FileResponse(
        path,
        media_type=media_type,
        headers={"Cache-Control": "no-store"},
    )
