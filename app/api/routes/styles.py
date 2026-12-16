"""视频风格列表接口。"""

from __future__ import annotations

from fastapi import APIRouter

from app.agents.remotion.styles import DEFAULT_STYLE_ID, list_styles
from app.schemas.core import StyleListRead, StyleRead

router = APIRouter(prefix="/api/v1", tags=["styles"])


@router.get("/styles", response_model=StyleListRead)
async def get_styles() -> StyleListRead:
    return StyleListRead(
        default_style_id=DEFAULT_STYLE_ID,
        styles=[
            StyleRead(
                id=style.id,
                name=style.name,
                name_en=style.name_en,
                tagline=style.tagline,
                description=style.description,
                palette=style.palette,
                highlights=style.highlights,
                preview=style.preview,
            )
            for style in list_styles()
        ],
    )
