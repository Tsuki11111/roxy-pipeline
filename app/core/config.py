"""应用配置与环境变量。"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE_PATH = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: str = "dev"
    app_name: str = "Roxy Pipeline"

    # local dev defaults to SQLite so the API can run without Docker
    database_url: str = "sqlite+aiosqlite:///./data/db/roxy.db"

    # Service endpoints are environment-driven. The defaults below are
    # local-only fallbacks; business code must always read them from Settings.
    redis_url: str = "redis://localhost:6380/0"
    celery_broker_url: str = "redis://localhost:6380/0"

    output_root: str = "./output"
    output_keep_versions: int = 2
    frontend_dist_dir: str = "./web/dist"

    app_secret_key: str = "dev-only-change-me"
    jwt_secret: str = "dev-only-change-me"

    # LLM (M2 script agent). The key itself only lives in the local .env.
    llm_provider: str = "deepseek"
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-flash"
    llm_timeout_s: float = 120.0
    llm_metrics_enabled: bool = True
    deepseek_thinking_enabled: bool = False
    deepseek_reasoning_effort: str = "high"
    custom_llm_base_url: str = ""
    custom_llm_api_key: str = ""
    custom_llm_model: str = ""

    # Image generation (Seedream). IMAGE_PROVIDER=mock can be used when the
    # Ark image model is not enabled.
    image_provider: str = "ark"
    ark_api_key: str = ""
    ark_base_url: str = "https://ark.cn-beijing.volces.com/api/v3"
    ark_model_strong: str = ""
    ark_model_vision: str = ""
    ark_image_model: str = "doubao-seedream-5-0-pro-260628"
    custom_image_base_url: str = ""
    custom_image_api_key: str = ""
    custom_image_model: str = ""
    image_size: str = "1080x1920"
    image_candidates: int = 4
    asset_agent_tmp_dir: str = "./tmp/asset_agent"
    asset_agent_max_count: int = 3

    script_article_max_chars: int = 30000

    storyboard_max_repairs: int = 2

    # M4 local TTS: IndexTTS2 zero-shot voice cloning. The model runs in an
    # isolated Python 3.11 environment and is kept resident behind a local
    # HTTP service; paths stay local defaults and can be overridden in .env.
    tts_provider: str = "indextts2"
    tts_indextts_python: str = "./data/tools/indextts-venv/Scripts/python.exe"
    tts_indextts_repo: str = "./data/tools/IndexTTS2"
    tts_indextts_model_dir: str = "./data/assets/voice/indextts2/IndexTTS-2"
    tts_indextts_server: str = "./scripts/runtime/indextts_server.py"
    tts_indextts_ref_audio: str = "./data/assets/voice/indextts2/reference.wav"
    tts_indextts_url: str = "http://127.0.0.1:8765"
    tts_indextts_use_fp16: bool = True
    tts_indextts_semantic_on_cpu: bool = True
    tts_unload_after_voice: bool = True
    tts_indextts_load_timeout_s: float = 600.0
    tts_indextts_timeout_s: float = 600.0
    tts_indextts_log: str = "./data/logs/indextts_server.log"

    # M4.1 voice track. Sentence audio is content-addressed under audio_root;
    # gaps are inserted between lines so audio length matches shot durations.
    audio_root: str = "./data/audio"
    voice_pause_ms: int = 180
    voice_auto_align: bool = True
    voice_auto_render: bool = True

    # M4.2 character-level forced alignment (WhisperX's Chinese wav2vec2 model).
    align_python: str = "./data/tools/indextts-venv/Scripts/python.exe"
    align_script: str = "./scripts/runtime/align_words.py"
    align_repo: str = "./data/tools/IndexTTS2"
    align_model_dir: str = "./data/assets/voice/align/wav2vec2-chinese"
    align_device: str = "cuda"
    align_level: Literal["sentence", "char"] = "sentence"
    align_use_normalizer: bool = True
    align_stop_tts: bool = True
    align_timeout_s: float = 1800.0

    # M5 ops: mark RUNNING nodes without heartbeat as failed so they can resume.
    reconciler_stale_s: int = 1800
    reconciler_interval_s: int = 60
    cleanup_interval_s: int = 86400
    tmp_renders_retention_days: int = 7
    tmp_remotion_retention_days: int = 30
    package_dir: str = "./tmp/packages"

    celery_task_always_eager: bool = False
    outbox_poll_interval_s: float = 5.0
    render_dir: str = "./tmp/renders"
    remotion_enabled: bool = True
    remotion_auto_codegen: bool = True
    remotion_docker_bin: str = "docker"
    remotion_image: str = "roxy-remotion:4.0.539"
    remotion_work_root: str = "./tmp/remotion"
    remotion_codegen_concurrency: int = 3
    remotion_codegen_max_shots: int = 200
    remotion_validate_timeout_s: float = 300.0
    remotion_render_timeout_s: float = 600.0
    # 沙箱确定性布局探针：关键帧渲染 + DOM 边界检查，不通过时自动打回重生成。
    remotion_layout_probe_enabled: bool = True
    remotion_probe_frames: str = "0.92"
    remotion_probe_timeout_s: float = 600.0
    remotion_shot_max_tokens: int = 40960
    remotion_only: bool = True
    remotion_version: str = "4.0.539"
    # 渲染时由镜头 Agent 自主调用 DeepSeek 联网工具搜索网络图片；失败自动降级。
    remotion_web_search_enabled: bool = True
    remotion_web_search_max_images: int = 2
    remotion_web_search_timeout_s: float = 180.0
    remotion_progress_enabled: bool = True
    # 常规镜头 codegen 默认关闭思考；失败/截断镜头重试时再升级思考。
    remotion_thinking_enabled: bool = False
    remotion_reasoning_effort: str = "low"
    remotion_retry_thinking_enabled: bool = True
    remotion_retry_reasoning_effort: str = "low"
    # 全片视觉规划：一次规划调用生成 episode.visual_plan，分镜组/镜头按规划切片生成。
    remotion_visual_plan_enabled: bool = True
    remotion_plan_max_tokens: int = 24576
    remotion_plan_thinking_enabled: bool = True
    remotion_plan_reasoning_effort: str = "high"
    # 开启思考时额外加在正文 max_tokens 上的思考预算，避免思考 token 挤占正文输出额度。
    remotion_thinking_token_budget: int = 32768
    render_progress_enabled: bool = True
    renderer_version: str = "m6.5-black-subtitle"
    asset_storage: str = "local"
    asset_root: str = "./data/assets"


def normalize_provider_id(value: str | None) -> str:
    return (value or "").strip().lower().replace("-", "_")


def active_llm_model(settings: Settings) -> str:
    provider = normalize_provider_id(settings.llm_provider)
    if provider == "ark":
        return settings.ark_model_strong
    if provider == "openai_compatible":
        return settings.custom_llm_model
    return settings.deepseek_model


def active_image_model(settings: Settings) -> str:
    provider = normalize_provider_id(settings.image_provider)
    if provider == "mock":
        return "mock"
    if provider == "openai_compatible":
        return settings.custom_image_model
    return settings.ark_image_model


def active_image_provider_label(settings: Settings) -> str:
    provider = normalize_provider_id(settings.image_provider)
    if provider == "ark":
        return "volcengine"
    if provider == "openai_compatible":
        return "openai_compatible"
    return "mock"


_settings_lock = threading.Lock()
_settings_cache: Settings | None = None
_settings_cache_key: tuple[str, int, int] | None = None


def _env_stamp(path: Path) -> tuple[str, int, int]:
    try:
        stat = path.stat()
        return (str(path), stat.st_mtime_ns, stat.st_size)
    except OSError:
        return (str(path), -1, -1)


def get_settings() -> Settings:
    global _settings_cache, _settings_cache_key
    path = Path(ENV_FILE_PATH)
    key = _env_stamp(path)
    with _settings_lock:
        if _settings_cache is None or _settings_cache_key != key:
            _settings_cache = Settings(_env_file=str(path))
            _settings_cache_key = key
        return _settings_cache


def clear_settings_cache() -> None:
    global _settings_cache, _settings_cache_key
    with _settings_lock:
        _settings_cache = None
        _settings_cache_key = None
