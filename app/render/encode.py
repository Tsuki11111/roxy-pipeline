"""ffmpeg 编码、拼接与响度处理。"""

from __future__ import annotations

import subprocess
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg

from app.media.bgm import resolve_bgm_path
from app.render.models import BgmSpec


@lru_cache(maxsize=1)
def get_ffmpeg() -> str:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-encoders"],
        capture_output=True,
        text=True,
        check=True,
    )
    if "libx264" not in result.stdout:
        raise RuntimeError(
            "ffmpeg has no libx264 encoder; install a full ffmpeg build "
            "(imageio-ffmpeg should provide one)"
        )
    return ffmpeg


def start_segment(ffmpeg: str, out: Path, fps: int) -> subprocess.Popen:
    out.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "image2pipe",
            "-framerate",
            str(fps),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(fps),
            "-g",
            str(fps * 2),
            "-keyint_min",
            str(fps),
            "-sc_threshold",
            "0",
            "-an",
            str(out),
        ],
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def finish_segment(proc: subprocess.Popen) -> None:
    assert proc.stdin is not None
    proc.stdin.close()
    stderr = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg segment failed:\n{stderr}")


def _bgm_mux_args(
    video_only: Path,
    duration_ms: int,
    audio_path: Path | None,
    bgm: BgmSpec,
) -> list[str] | None:
    """构造叠加并裁剪背景音乐的混音参数；窗口为空时返回 None。"""
    start_ms = max(0, int(bgm.timeline_start_ms))
    source_in_ms = max(0, int(bgm.source_in_ms))
    source_out_ms = max(source_in_ms, int(bgm.source_out_ms))
    available_ms = max(0, duration_ms - start_ms)
    clip_ms = min(source_out_ms - source_in_ms, available_ms)
    if clip_ms <= 0:
        return None
    bgm_path = resolve_bgm_path(bgm.path)
    if not bgm_path.is_file():
        raise FileNotFoundError(f"background music not found: {bgm_path}")

    duration_s = duration_ms / 1000
    clip_s = clip_ms / 1000
    volume = max(0.0, min(1.0, float(bgm.volume)))
    fade_in_s = min(0.8, clip_s / 4)
    fade_out_s = min(1.5, clip_s / 3)
    fade_out_start_s = max(0.0, clip_s - fade_out_s)
    filter_complex = (
        f"[1:a]aresample=48000,"
        f"aformat=sample_fmts=fltp:channel_layouts=stereo,"
        f"apad=whole_dur={duration_s:.3f}[voice];"
        f"[2:a]aresample=48000,"
        f"aformat=sample_fmts=fltp:channel_layouts=stereo,"
        f"volume={volume:.4f},"
        f"afade=t=in:st=0:d={fade_in_s:.3f},"
        f"afade=t=out:st={fade_out_start_s:.3f}:d={fade_out_s:.3f},"
        f"adelay={start_ms}:all=1[bgm];"
        f"[voice][bgm]amix=inputs=2:duration=first:dropout_transition=0:"
        f"normalize=0,alimiter=limit=0.98[aout]"
    )
    if audio_path is not None:
        if not audio_path.is_file():
            raise FileNotFoundError(f"voice track not found: {audio_path}")
        inputs = ["-i", str(video_only), "-i", str(audio_path)]
    else:
        inputs = [
            "-i",
            str(video_only),
            "-f",
            "lavfi",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=48000",
        ]
    inputs += [
        "-ss",
        f"{source_in_ms / 1000:.3f}",
        "-t",
        f"{clip_s:.3f}",
        "-i",
        str(bgm_path),
    ]
    return [
        *inputs,
        "-filter_complex",
        filter_complex,
        "-map",
        "0:v:0",
        "-map",
        "[aout]",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-t",
        f"{duration_s:.3f}",
    ]


def concat_and_mux(
    ffmpeg: str,
    segments: list[Path],
    out: Path,
    duration_ms: int,
    audio_path: Path | None = None,
    bgm: BgmSpec | None = None,
) -> None:
    if not segments:
        raise ValueError("no segments to concat")
    list_file = out.parent / "segments.txt"
    lines = []
    for segment in segments:
        path = segment.resolve().as_posix().replace("'", "'\\''")
        lines.append(f"file '{path}'")
    list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    video_only = out.parent / "video_only.mp4"
    concat = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_file),
            "-c",
            "copy",
            str(video_only),
        ],
        capture_output=True,
        text=True,
    )
    if concat.returncode != 0:
        raise RuntimeError(f"ffmpeg concat failed:\n{concat.stderr[-2000:]}")

    duration_s = duration_ms / 1000
    if bgm is not None:
        bgm_args = _bgm_mux_args(video_only, duration_ms, audio_path, bgm)
        if bgm_args is not None:
            mux_args = bgm_args
        elif audio_path is not None:
            mux_args = [
                "-i",
                str(video_only),
                "-i",
                str(audio_path),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                "-shortest",
            ]
        else:
            mux_args = [
                "-i",
                str(video_only),
                "-f",
                "lavfi",
                "-i",
                "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-t",
                f"{duration_s:.3f}",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
            ]
    elif audio_path is not None:
        if not audio_path.is_file():
            raise FileNotFoundError(f"voice track not found: {audio_path}")
        mux_args = [
            "-i",
            str(video_only),
            "-i",
            str(audio_path),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-shortest",
        ]
    else:
        mux_args = [
            "-i",
            str(video_only),
            "-f",
            "lavfi",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-t",
            f"{duration_s:.3f}",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
        ]
    mux = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            *mux_args,
            "-movflags",
            "+faststart",
            str(out),
        ],
        capture_output=True,
        text=True,
    )
    if mux.returncode != 0:
        raise RuntimeError(f"ffmpeg mux failed:\n{mux.stderr[-2000:]}")
