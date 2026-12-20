"""背景音乐：文件存储、时长探测与格式规范化。"""

from __future__ import annotations

import subprocess
import uuid
from pathlib import Path

from app.core.config import get_settings
from app.storage.paths import relative_project_path

# 浏览器可直接播放的格式保留原文件；其余格式用 ffmpeg 转成 m4a 以便剪辑页试听。
BGM_SUFFIXES = {
    ".mp3",
    ".wav",
    ".m4a",
    ".aac",
    ".ogg",
    ".oga",
    ".opus",
    ".flac",
    ".wma",
    ".aif",
    ".aiff",
    ".webm",
}
BGM_BROWSER_SUFFIXES = {
    ".mp3",
    ".wav",
    ".m4a",
    ".ogg",
    ".oga",
    ".opus",
    ".flac",
    ".webm",
}
BGM_MEDIA_TYPES = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".ogg": "audio/ogg",
    ".oga": "audio/ogg",
    ".opus": "audio/ogg",
    ".flac": "audio/flac",
    ".wma": "audio/x-ms-wma",
    ".aif": "audio/aiff",
    ".aiff": "audio/aiff",
    ".webm": "audio/webm",
}
BGM_MAX_BYTES = 50 * 1024 * 1024
BGM_MIN_CLIP_MS = 300
BGM_DEFAULT_VOLUME = 0.3


def _ffmpeg() -> str:
    # 延迟导入，避免与 render.encode 对背景音乐路径工具的引用形成循环。
    from app.render.encode import get_ffmpeg

    return get_ffmpeg()


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _resolve_config_path(value: str) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = _project_root() / path
    return path.resolve()


def bgm_root() -> Path:
    """背景音乐存放目录；跟随 asset_root，默认 data/assets/bgm。"""
    return (_resolve_config_path(get_settings().asset_root) / "bgm").resolve()


def resolve_bgm_path(stored: str) -> Path:
    """把数据库中的路径还原成绝对路径（支持相对项目根或绝对路径）。"""
    path = Path(stored).expanduser()
    if not path.is_absolute():
        path = _project_root() / path
    return path.resolve()


def _store_path(path: Path) -> str:
    try:
        return relative_project_path(path)
    except ValueError:
        return str(path.resolve())


def is_within_bgm_root(path: Path) -> bool:
    return path.resolve().is_relative_to(bgm_root())


def probe_audio_duration_ms(path: Path) -> int:
    """用 ffmpeg 完整解码一遍音频，既校验可解码性又得到准确时长。"""
    result = subprocess.run(
        [
            _ffmpeg(),
            "-hide_banner",
            "-nostats",
            "-v",
            "error",
            "-progress",
            "pipe:1",
            "-i",
            str(path),
            "-vn",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise ValueError("无法解码音频文件，请确认格式正确且文件未损坏")
    times_us: list[int] = []
    for line in (result.stdout or "").splitlines():
        if line.startswith("out_time_us="):
            try:
                times_us.append(int(line.split("=", 1)[1]))
            except ValueError:
                continue
        elif line.startswith("out_time="):
            parts = line.split("=", 1)[1].split(":")
            if len(parts) == 3:
                try:
                    seconds = int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
                    times_us.append(int(seconds * 1_000_000))
                except ValueError:
                    continue
    duration_ms = round(max(times_us, default=0) / 1000)
    if duration_ms <= 0:
        raise ValueError("无法读取音频时长")
    return duration_ms


def _transcode_to_m4a(source: Path, target: Path) -> None:
    result = subprocess.run(
        [
            _ffmpeg(),
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(source),
            "-vn",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(target),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0 or not target.is_file():
        detail = (result.stderr or "").strip().splitlines()
        message = detail[-1] if detail else "未知错误"
        raise ValueError(f"音频转码失败：{message[-200:]}")


def save_bgm_file(episode_id: str, filename: str, data: bytes) -> dict:
    """校验并保存上传的背景音乐，返回元数据（不含时间线裁剪信息）。"""
    display_name = Path(filename).name.strip() or "background-music"
    suffix = Path(display_name).suffix.lower()
    if suffix not in BGM_SUFFIXES:
        allowed = " / ".join(sorted(item.lstrip(".").upper() for item in BGM_SUFFIXES))
        raise ValueError(f"不支持的音频格式，支持：{allowed}")
    if not data:
        raise ValueError("音频文件为空")
    if len(data) > BGM_MAX_BYTES:
        raise ValueError("音频文件不能超过 50MB")

    episode_dir = bgm_root() / episode_id
    episode_dir.mkdir(parents=True, exist_ok=True)
    file_id = uuid.uuid4().hex
    raw_path = episode_dir / f"{file_id}{suffix}"
    final_path = raw_path
    raw_path.write_bytes(data)
    try:
        if suffix not in BGM_BROWSER_SUFFIXES:
            final_path = episode_dir / f"{file_id}.m4a"
            _transcode_to_m4a(raw_path, final_path)
            raw_path.unlink(missing_ok=True)
        duration_ms = probe_audio_duration_ms(final_path)
        if duration_ms < BGM_MIN_CLIP_MS:
            raise ValueError("音频时长过短，至少需要 0.3 秒")
    except Exception:
        raw_path.unlink(missing_ok=True)
        if final_path != raw_path:
            final_path.unlink(missing_ok=True)
        raise
    return {
        "filename": display_name,
        "path": _store_path(final_path),
        "mime": BGM_MEDIA_TYPES.get(final_path.suffix.lower(), "application/octet-stream"),
        "duration_ms": duration_ms,
    }


def delete_bgm_file(stored: str | None) -> None:
    """只删除位于背景音乐目录内的托管文件，避免误删用户其他文件。"""
    if not stored:
        return
    path = resolve_bgm_path(stored)
    if not is_within_bgm_root(path):
        return
    path.unlink(missing_ok=True)
    try:
        path.parent.rmdir()
    except OSError:
        pass
