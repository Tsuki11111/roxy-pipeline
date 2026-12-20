"""系列归属与空系列清理辅助。"""

from __future__ import annotations

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.core import Episode, Series


async def count_series_episodes(session: AsyncSession, series_id: str) -> int:
    value = await session.scalar(
        select(func.count()).select_from(Episode).where(Episode.series_id == series_id)
    )
    return int(value or 0)


async def cleanup_empty_series(session: AsyncSession, series_id: str | None) -> bool:
    """系列至少保留一个视频；移除/切换最后一个视频后删除空系列。"""
    if not series_id:
        return False
    if await count_series_episodes(session, series_id) > 0:
        return False
    result = await session.execute(delete(Series).where(Series.id == series_id))
    return bool(result.rowcount)
