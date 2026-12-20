"""API 请求/响应 Pydantic 模型。"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.agents.script.validation import ValidationResult
from app.models.core import (
    AssetStatus,
    AssetType,
    EpisodeStatus,
    NodeStatus,
)
from app.agents.storyboard.models import RhythmReport


class HealthResponse(BaseModel):
    status: str
    env: str
    database: str


class SeriesCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    voice_profile: dict = Field(default_factory=dict)
    section_labels: list[str] = Field(default_factory=list)
    character_pack_id: str = "roxy"
    watermark: str = ""
    template_version: str = "v1"
    non_commercial: bool = True
    episode_ids: list[str] = Field(min_length=1)


class SeriesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    voice_profile: dict
    section_labels: list[str]
    character_pack_id: str
    watermark: str
    template_version: str
    non_commercial: bool
    created_at: datetime
    episode_count: int = 0


class EpisodeCreate(BaseModel):
    series_id: str | None = None
    title: str = Field(min_length=1, max_length=300)
    topic: str = ""


class EpisodeUpdate(BaseModel):
    series_id: str | None


class EpisodeBgmRead(BaseModel):
    filename: str
    path: str
    mime: str
    duration_ms: int
    timeline_start_ms: int
    source_in_ms: int
    source_out_ms: int
    volume: float


class EpisodeBgmUploadRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    data_base64: str


class EpisodeBgmUpdate(BaseModel):
    timeline_start_ms: int = Field(ge=0)
    source_in_ms: int = Field(ge=0)
    source_out_ms: int = Field(ge=0)
    volume: float = Field(default=0.3, ge=0.0, le=1.0)


class EpisodeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    series_id: str | None
    title: str
    topic: str
    style_ids: list[str] = Field(default_factory=list)
    group_styles: dict[str, str] = Field(default_factory=dict)
    target_duration_s: int
    estimated_duration_s: int | None
    duration_source: str
    status: EpisodeStatus
    health: str
    current_node: str | None
    output_path: str | None
    render_spec: dict | None
    script_meta: dict | None
    storyboard_meta: dict | None
    audio_path: str | None
    audio_meta: dict | None
    bgm: EpisodeBgmRead | None = None
    output_meta: dict | None
    remotion_meta: dict | None = None
    render_progress: dict | None = None
    version: int
    created_at: datetime
    updated_at: datetime

    @field_validator("style_ids", mode="before")
    @classmethod
    def _none_style_ids(cls, value: object) -> object:
        return value or []

    @field_validator("group_styles", mode="before")
    @classmethod
    def _none_group_styles(cls, value: object) -> object:
        return value or {}


class EpisodeActionAccepted(BaseModel):
    episode_id: str
    status: EpisodeStatus
    node_key: str
    operation_id: str


class LlmCacheCallRead(BaseModel):
    created_at: datetime
    kind: str
    model: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cache_hit_tokens: int = 0
    cache_miss_tokens: int = 0
    cache_hit_rate: float | None = None
    latency_ms: int = 0
    episode_id: str | None = None


class LlmCacheStatsRead(BaseModel):
    available: bool = True
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cache_hit_tokens: int = 0
    cache_miss_tokens: int = 0
    cache_hit_rate: float | None = None
    recent_calls: int = 0
    recent_hit_rate: float | None = None
    updated_at: datetime | None = None
    recent: list[LlmCacheCallRead] = Field(default_factory=list)


class EpisodeCacheMetricsRead(BaseModel):
    episode_id: str
    episode: LlmCacheStatsRead
    overall: LlmCacheStatsRead


class EpisodeStyleRequest(BaseModel):
    style_ids: list[str] = Field(default_factory=list, max_length=20)


class EpisodeGroupStyleRequest(BaseModel):
    group_key: str = Field(min_length=1, max_length=200)
    style_id: str = Field(min_length=1, max_length=64)


class EpisodeGroupStylesRequest(BaseModel):
    group_styles: dict[str, str] = Field(default_factory=dict)


class StyleGroupRead(BaseModel):
    key: str
    label: str
    shot_ids: list[str]
    shot_seqs: list[int]
    style_id: str


class EpisodeStyleStateRead(BaseModel):
    episode_id: str
    style_ids: list[str]
    groups: list[StyleGroupRead]


class StyleRead(BaseModel):
    id: str
    name: str
    name_en: str
    tagline: str
    description: str
    palette: list[str]
    highlights: list[str]
    preview: str | None = None


class StyleListRead(BaseModel):
    default_style_id: str
    styles: list[StyleRead]


class LineRevisionRequest(BaseModel):
    line_id: str
    text: str = Field(min_length=1, max_length=200)


class ScriptLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    episode_id: str
    seq: int
    speaker: str
    section: str
    text: str
    char_count: int
    version: int


class LineRevisionAccepted(EpisodeActionAccepted):
    line: ScriptLineRead


class ShotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    episode_id: str
    script_line_id: str
    seq: int
    duration_ms: int
    card_type: str
    card_payload: dict
    character_image: str | None
    character_position: str
    bg: str
    transition: str
    cache_key: str | None
    template_version: str
    continuity_group: str | None = None
    scene_meta: dict | None = None
    line_ids: list[str] = Field(default_factory=list)
    line_seqs: list[int] = Field(default_factory=list)
    line_count: int = 0


class NodeRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    episode_id: str
    node_key: str
    parent_id: str | None
    status: NodeStatus
    input_hash: str
    cache_key: str | None
    attempt: int
    error: str | None
    started_at: datetime | None
    finished_at: datetime | None
    heartbeat_at: datetime | None
    output_ref: str | None


class ScriptRead(BaseModel):
    episode_id: str
    status: EpisodeStatus
    meta: dict | None
    estimated_duration_s: int | None
    lines: list[ScriptLineRead]
    validation: ValidationResult


class ScriptLineUpdate(BaseModel):
    text: str = Field(min_length=1, max_length=200)


class ScriptOptimizeRequest(BaseModel):
    apply: bool = True
    instructions: str = Field(default="", max_length=1000)


class ScriptOptimizeRead(BaseModel):
    episode_id: str
    applied: bool
    changed_count: int
    lines: list[dict]
    validation: ValidationResult


class ArticleImportRequest(BaseModel):
    article: str = Field(min_length=1, max_length=30000)
    optimize: bool = True
    instructions: str = Field(default="", max_length=1000)


class ArticleImportRead(BaseModel):
    episode_id: str
    status: EpisodeStatus
    summary: str
    outline: list[dict]
    estimated_duration_s: int | None
    validation: ValidationResult
    optimized: bool
    optimization_error: str | None
    lines: list[ScriptLineRead]


class ScriptLineUpdateResult(BaseModel):
    line: ScriptLineRead
    validation: ValidationResult


class StoryboardRead(BaseModel):
    episode_id: str
    status: EpisodeStatus
    meta: dict | None
    shots: list[ShotRead]
    rhythm: RhythmReport


class LineAudioRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    script_line_id: str
    line_version: int
    speaker: str
    provider: str
    model: str
    path: str
    duration_ms: int
    sample_rate: int
    checksum: str
    created_at: datetime
    seq: int | None = None


class EpisodeAudioRead(BaseModel):
    episode_id: str
    status: EpisodeStatus
    audio_path: str | None
    meta: dict | None
    lines: list[LineAudioRead]


class ShotUpdate(BaseModel):
    card_type: str | None = None
    card_style: str | None = None
    card_text: str | None = Field(default=None, max_length=500)
    character_image: str | None = None
    character_position: str | None = None
    character_height: int | None = Field(default=None, ge=500, le=1200)
    character_scale: float | None = Field(default=None, ge=0.5, le=1.5)
    character_bottom: int | None = Field(default=None, ge=0, le=300)
    duration_ms: int | None = None
    bg: str | None = None
    transition: str | None = None
    motion: str | None = None
    move: str | None = None
    overlay_image: str | None = None
    overlay_position: str | None = None
    overlay_width_px: int | None = Field(default=None, ge=40, le=1900)
    overlay_bottom: int | None = Field(default=None, ge=0, le=1080)
    overlay_opacity: float | None = Field(default=None, ge=0.0, le=1.0)
    overlay_blend: Literal["normal", "multiply"] | None = None


class ShotUpdateResult(BaseModel):
    shot: ShotRead
    rhythm: RhythmReport


class RemotionGenerateRequest(BaseModel):
    shot_ids: list[str] | None = None


class RemotionReviseRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=4000)


class RemotionShotRead(BaseModel):
    id: str
    episode_id: str
    shot_id: str
    seq: int
    composition_id: str
    code_hash: str
    code_path: str
    status: str
    error: str | None
    attempts: int
    prompt_hash: str | None
    model: str | None
    image_digest: str | None


class RemotionEpisodeRead(BaseModel):
    episode_id: str
    status: EpisodeStatus
    health: str
    style_ids: list[str] = Field(default_factory=list)
    group_styles: dict[str, str] = Field(default_factory=dict)
    meta: dict | None
    visual_plan: dict | None = None
    shots: list[RemotionShotRead]


class RemotionCodeRead(BaseModel):
    shot: RemotionShotRead
    code: str


class AssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    type: AssetType
    name: str
    reuse_key: str
    path: str
    checksum: str
    width: int
    height: int
    mime: str
    source: str
    provider: str | None
    model: str | None
    prompt: str | None
    seed: str | None
    reference: str | None
    tags: list
    meta: dict
    status: AssetStatus
    created_at: datetime


class AssetExportRequest(BaseModel):
    ids: list[str] = Field(min_length=1, max_length=500)


class AssetImportItem(BaseModel):
    type: AssetType
    name: str = Field(min_length=1, max_length=200)
    reuse_key: str = Field(min_length=1, max_length=200)
    source: str = Field(default="import", max_length=50)
    status: AssetStatus = AssetStatus.CANDIDATE
    provider: str | None = Field(default=None, max_length=50)
    model: str | None = Field(default=None, max_length=100)
    prompt: str | None = None
    seed: str | None = Field(default=None, max_length=100)
    reference: str | None = Field(default=None, max_length=500)
    tags: list[str] = Field(default_factory=list)
    meta: dict = Field(default_factory=dict)
    exported_file: str | None = None


class AssetImportResult(BaseModel):
    total: int
    imported: int
    skipped: int
    failed: int
    errors: list[str]


class AssetUploadRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=200)
    data_base64: str
    asset_type: AssetType = AssetType.PROP
    name: str | None = Field(default=None, max_length=200)


class ImagePromptRequest(BaseModel):
    description: str = Field(min_length=1, max_length=2000)


class ImagePromptRead(BaseModel):
    prompt: str


class SeedreamGenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    size: str = "1024x1024"
    count: int = Field(default=1, ge=1, le=4)


class SeedreamGenerateResponse(BaseModel):
    prompt: str
    size: str
    assets: list[AssetRead]


class AssetGenerateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    asset_type: Literal["background", "prop", "icon", "cover"] | None = None
    count: int = Field(default=1, ge=1, le=3)
    auto_approve: bool = False
    force: bool = False


class EpisodeAssetGenerateRequest(BaseModel):
    asset_type: Literal["background", "prop", "icon", "cover"] | None = None
    count: int = Field(default=1, ge=1, le=3)
    auto_approve: bool = False
    force: bool = False


class AssetAgentItem(BaseModel):
    status: Literal["reused", "existing_candidate", "generated"]
    asset: AssetRead


class AssetGenerateResponse(BaseModel):
    text: str
    episode_id: str | None = None
    items: list[AssetAgentItem]
    plans: list[dict]


class ProviderProfileRead(BaseModel):
    id: str
    name: str
    kind: str
    base_url: str
    model: str
    api_key_set: bool
    api_key_hint: str
    active: bool


class ModelConfigRead(BaseModel):
    llm_provider: str
    image_provider: str
    tts_provider: str
    web_search_available: bool
    llm_profiles: list[ProviderProfileRead]
    image_profiles: list[ProviderProfileRead]


class LlmProfilePayload(BaseModel):
    name: str = Field(default="", max_length=100)
    kind: Literal["deepseek", "ark", "openai_compatible"]
    base_url: str = Field(default="", max_length=500)
    model: str = Field(default="", max_length=200)
    api_key: str | None = Field(default=None, max_length=500)


class ImageProfilePayload(BaseModel):
    name: str = Field(default="", max_length=100)
    kind: Literal["ark", "openai_compatible", "mock"]
    base_url: str = Field(default="", max_length=500)
    model: str = Field(default="", max_length=200)
    api_key: str | None = Field(default=None, max_length=500)


class LlmProbePayload(LlmProfilePayload):
    profile_id: str | None = None


class ImageProbePayload(ImageProfilePayload):
    profile_id: str | None = None


class ModelListResult(BaseModel):
    models: list[str]


class ProviderTestResult(BaseModel):
    ok: bool
    message: str
