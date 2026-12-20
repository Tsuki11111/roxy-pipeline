"""Remotion Docker 沙箱调用与工作目录管理。"""

from __future__ import annotations

import logging
import os
import subprocess
from pathlib import Path
from uuid import uuid4

from app.core.config import get_settings
from app.storage.paths import PROJECT_ROOT

logger = logging.getLogger(__name__)


class RemotionDockerError(RuntimeError):
    pass


def workdir_for(episode_id: str) -> Path:
    settings = get_settings()
    root = Path(settings.remotion_work_root).expanduser()
    if not root.is_absolute():
        root = PROJECT_ROOT / root
    return root.resolve() / episode_id


def _docker() -> str:
    return get_settings().remotion_docker_bin


def image_available() -> bool:
    settings = get_settings()
    try:
        result = subprocess.run(
            [_docker(), "image", "inspect", settings.remotion_image],
            capture_output=True,
            text=True,
            timeout=20,
            env={**os.environ, "MSYS_NO_PATHCONV": "1"},
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


def image_digest() -> str | None:
    settings = get_settings()
    try:
        result = subprocess.run(
            [
                _docker(),
                "image",
                "inspect",
                settings.remotion_image,
                "--format",
                "{{.Id}}",
            ],
            capture_output=True,
            text=True,
            timeout=20,
            env={**os.environ, "MSYS_NO_PATHCONV": "1"},
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def _mount(source: Path, target: str, *, read_only: bool = False) -> list[str]:
    mode = "ro" if read_only else "rw"
    return ["-v", f"{source.resolve()}:{target}:{mode}"]


def _remove_container(name: str) -> None:
    try:
        subprocess.run(
            [_docker(), "rm", "-f", name],
            capture_output=True,
            text=True,
            timeout=20,
            env={**os.environ, "MSYS_NO_PATHCONV": "1"},
        )
    except (OSError, subprocess.SubprocessError):
        logger.warning("failed to remove sandbox container %s", name)


def _run(
    workdir: Path,
    script: str,
    args: list[str],
    *,
    timeout: float,
) -> str:
    settings = get_settings()
    out_dir = workdir / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    container_name = f"roxy-remotion-{uuid4().hex[:12]}"
    command = [
        _docker(),
        "run",
        "--rm",
        "--init",
        "--name",
        container_name,
        "--label",
        "roxy.pipeline=remotion",
        "--network",
        "none",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,size=1g,mode=1777",
        "--tmpfs",
        "/app/node_modules/.cache:rw,size=512m",
        "--user",
        "10001",
        "--cpus",
        "2",
        "-m",
        "3g",
        "--memory-swap",
        "3g",
        "--pids-limit",
        "256",
        "-e",
        "TMPDIR=/tmp",
        *_mount(workdir / "src", "/app/src", read_only=True),
        *_mount(workdir / "public", "/app/public", read_only=True),
        *_mount(out_dir, "/app/out"),
        settings.remotion_image,
        "node",
        f"/app/scripts/{script}",
        *args,
    ]
    env = {**os.environ, "MSYS_NO_PATHCONV": "1"}
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired as exc:
        _remove_container(container_name)
        raise RemotionDockerError(
            f"Remotion sandbox timed out after {timeout:.0f}s"
        ) from exc
    except OSError as exc:
        _remove_container(container_name)
        raise RemotionDockerError(f"cannot run docker: {exc}") from exc
    except BaseException:
        _remove_container(container_name)
        raise
    output = (result.stdout or "") + (result.stderr or "")
    if result.returncode != 0:
        raise RemotionDockerError(output.strip()[-5000:] or "Remotion failed")
    return output


def validate_workdir(workdir: Path) -> str:
    if not image_available():
        raise RemotionDockerError(
            "Remotion image not available; build infra/remotion first"
        )
    return _run(
        workdir,
        "validate.mjs",
        [],
        timeout=get_settings().remotion_validate_timeout_s,
    )


def probe_workdir(workdir: Path, *, frames: str | None = None) -> str:
    if not image_available():
        raise RemotionDockerError(
            "Remotion image not available; build infra/remotion first"
        )
    settings = get_settings()
    frame_arg = (frames or settings.remotion_probe_frames or "0.92").strip()
    return _run(
        workdir,
        "probe.mjs",
        ["--frames", frame_arg],
        timeout=settings.remotion_probe_timeout_s,
    )


def render_shot(
    workdir: Path,
    composition_id: str,
    output_name: str = "shot.mp4",
) -> Path:
    if not image_available():
        raise RemotionDockerError(
            "Remotion image not available; build infra/remotion first"
        )
    _run(
        workdir,
        "render-shot.mjs",
        ["--comp", composition_id, "--out", f"/app/out/{output_name}"],
        timeout=get_settings().remotion_render_timeout_s,
    )
    output = workdir / "out" / output_name
    if not output.is_file() or output.stat().st_size == 0:
        raise RemotionDockerError(f"Remotion produced no video: {output}")
    return output
