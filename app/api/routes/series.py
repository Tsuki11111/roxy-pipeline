"""系列 CRUD 接口。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.series import cleanup_empty_series
from app.db.session import get_session
from app.models.core import Episode, Series
from app.schemas.core import SeriesCreate, SeriesRead

router = APIRouter(prefix="/api/v1/series", tags=["series"])


def _series_read(series: Series, episode_count: int) -> SeriesRead:
    return SeriesRead.model_validate(series).model_copy(
        update={"episode_count": episode_count}
    )


@router.post("", response_model=SeriesRead, status_code=status.HTTP_201_CREATED)
async def create_series(
    payload: SeriesCreate,
    session: AsyncSession = Depends(get_session),
) -> SeriesRead:
    existing = await session.scalar(select(Series).where(Series.name == payload.name))
    if existing is not None:
        raise HTTPException(status_code=409, detail="series name already exists")
    episode_ids = list(dict.fromkeys(payload.episode_ids))
    episodes = list(
        await session.scalars(select(Episode).where(Episode.id.in_(episode_ids)))
    )
    found_ids = {episode.id for episode in episodes}
    missing = [episode_id for episode_id in episode_ids if episode_id not in found_ids]
    if missing:
        raise HTTPException(status_code=404, detail=f"episode not found: {missing[0]}")

    series = Series(**payload.model_dump(exclude={"episode_ids"}))
    session.add(series)
    await session.flush()
    old_series_ids: set[str] = set()
    for episode in episodes:
        if episode.series_id and episode.series_id != series.id:
            old_series_ids.add(episode.series_id)
        episode.series_id = series.id
    await session.flush()
    for old_series_id in old_series_ids:
        await cleanup_empty_series(session, old_series_id)
    await session.commit()
    await session.refresh(series)
    return _series_read(series, len(episodes))


@router.get("", response_model=list[SeriesRead])
async def list_series(session: AsyncSession = Depends(get_session)) -> list[SeriesRead]:
    result = await session.scalars(select(Series).order_by(Series.created_at.desc()))
    series_list = list(result)
    count_rows = await session.execute(
        select(Episode.series_id, func.count())
        .where(Episode.series_id.is_not(None))
        .group_by(Episode.series_id)
    )
    counts = {series_id: int(count) for series_id, count in count_rows.all()}
    return [
        _series_read(series, counts.get(series.id, 0)) for series in series_list
    ]


@router.get("/{series_id}", response_model=SeriesRead)
async def get_series(
    series_id: str,
    session: AsyncSession = Depends(get_session),
) -> SeriesRead:
    series = await session.get(Series, series_id)
    if series is None:
        raise HTTPException(status_code=404, detail="series not found")
    count = await session.scalar(
        select(func.count()).select_from(Episode).where(Episode.series_id == series_id)
    )
    return _series_read(series, int(count or 0))


@router.delete("/{series_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_series(
    series_id: str,
    session: AsyncSession = Depends(get_session),
) -> Response:
    series = await session.get(Series, series_id)
    if series is None:
        raise HTTPException(status_code=404, detail="series not found")
    await session.execute(
        update(Episode).where(Episode.series_id == series_id).values(series_id=None)
    )
    await session.execute(delete(Series).where(Series.id == series_id))
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
