"""渲染阶段的 DeepSeek 联网图片搜索、下载与资产持久化。"""

from __future__ import annotations

import asyncio
import hashlib
import io
import ipaddress
import json
import logging
import shutil
import socket
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from PIL import Image, ImageOps
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.remotion.prompts import load_prompt
from app.assets.store import ingest_asset
from app.core.config import get_settings
from app.models.core import Asset, AssetStatus, AssetType
from app.storage import paths as storage_paths
from app.storage.assets import sha256_file

logger = logging.getLogger(__name__)

WEB_INDEX_NAME = "web_images.json"
MAX_IMAGE_BYTES = 12 * 1024 * 1024
MAX_IMAGE_SIDE = 1600
MAX_IMAGE_PIXELS = 40_000_000
MIN_IMAGE_LONG_SIDE = 480
MIN_IMAGE_SHORT_SIDE = 180
USER_AGENT = (
    "Mozilla/5.0 (compatible; RoxyPipeline/1.0; personal non-commercial video project)"
)


def _asset_root() -> Path:
    root = Path(get_settings().asset_root).expanduser()
    if not root.is_absolute():
        root = storage_paths.PROJECT_ROOT / root
    return root.resolve()


_FAKE_IP_NETWORK = ipaddress.ip_network("198.18.0.0/15")


def _is_public_host(host: str) -> bool:
    literal = host.strip("[]")
    try:
        literal_address = ipaddress.ip_address(literal)
        return literal_address.is_global
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return False
    if not infos:
        return False
    for info in infos:
        ip = str(info[4][0]).split("%", 1)[0]
        try:
            address = ipaddress.ip_address(ip)
        except ValueError:
            return False
        if isinstance(address, ipaddress.IPv4Address) and address in _FAKE_IP_NETWORK:
            # 本机代理/TUN 的 fake-IP DNS 会把公网域名解析到 198.18.0.0/15。
            continue
        if not address.is_global:
            return False
    return True


async def _ensure_public_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError(f"unsupported image url: {url}")
    host = parsed.hostname.lower()
    if host == "localhost" or host.endswith((".local", ".internal")):
        raise ValueError(f"private image host: {host}")
    if not await asyncio.to_thread(_is_public_host, host):
        raise ValueError(f"image host is not public: {host}")


async def fetch_web_image(url: str, *, timeout_s: float = 30.0) -> bytes:
    """下载网络图片，限制大小/类型，并阻止访问本机与内网地址。"""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "image/avif,image/webp,image/png,image/jpeg,image/*;q=0.8",
    }
    current = url
    async with httpx.AsyncClient(
        timeout=timeout_s, follow_redirects=False, headers=headers
    ) as client:
        for _ in range(5):
            await _ensure_public_url(current)
            async with client.stream("GET", current) as response:
                if response.status_code in {301, 302, 303, 307, 308}:
                    location = response.headers.get("location")
                    if not location:
                        raise ValueError("redirect without location")
                    current = urljoin(current, location)
                    continue
                response.raise_for_status()
                content_type = (
                    (response.headers.get("content-type") or "")
                    .split(";", 1)[0]
                    .strip()
                    .lower()
                )
                if content_type and not (
                    content_type.startswith("image/")
                    or content_type in {"application/octet-stream", "binary/octet-stream"}
                ):
                    raise ValueError(f"not an image content-type: {content_type}")
                chunks: list[bytes] = []
                total = 0
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > MAX_IMAGE_BYTES:
                        raise ValueError("image too large")
                    chunks.append(chunk)
                data = b"".join(chunks)
                if not data:
                    raise ValueError("empty image")
                return data
        raise ValueError("too many redirects")


def normalize_web_image(data: bytes) -> tuple[bytes, str, int, int]:
    with Image.open(io.BytesIO(data)) as image:
        width, height = image.size
        long_side, short_side = max(width, height), min(width, height)
        if width * height > MAX_IMAGE_PIXELS:
            raise ValueError(f"image has too many pixels: {width}x{height}")
        if long_side < MIN_IMAGE_LONG_SIDE or short_side < MIN_IMAGE_SHORT_SIDE:
            raise ValueError(f"image too small: {width}x{height}")
        image.load()
        image = ImageOps.exif_transpose(image)
        if max(image.size) > MAX_IMAGE_SIDE:
            image.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE), Image.LANCZOS)
        has_alpha = image.mode in {"RGBA", "LA"} or (
            image.mode == "P" and "transparency" in image.info
        )
        buffer = io.BytesIO()
        if has_alpha:
            converted = image.convert("RGBA")
            converted.save(buffer, format="PNG", optimize=True)
            return buffer.getvalue(), ".png", converted.width, converted.height
        converted = image.convert("RGB")
        converted.save(buffer, format="JPEG", quality=88, optimize=True)
        return buffer.getvalue(), ".jpg", converted.width, converted.height


def _write_web_file(
    data: bytes, suffix: str, workdir: Path
) -> tuple[str, str, str]:
    checksum = hashlib.sha256(data).hexdigest()
    target_dir = _asset_root() / AssetType.WEB_IMAGE.value
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{checksum[:16]}{suffix}"
    if not target.exists():
        target.write_bytes(data)
    rel = storage_paths.relative_project_path(target)
    public = workdir / "public" / "assets"
    public.mkdir(parents=True, exist_ok=True)
    copy_target = public / f"{checksum[:16]}{suffix}"
    if not copy_target.exists() or sha256_file(copy_target) != checksum:
        shutil.copy2(target, copy_target)
    return rel, checksum, f"assets/{checksum[:16]}{suffix}"


async def search_web_images_for_shot(
    llm,
    *,
    context: dict[str, Any],
    payload: dict[str, Any],
    workdir: Path,
    max_images: int,
    timeout_s: float,
    instruction: str = "",
    existing_images: list[dict[str, Any]] | None = None,
    fetch_image=None,
) -> list[dict[str, Any]]:
    chat = getattr(llm, "chat_web_search_json", None)
    if (
        chat is None
        or max_images <= 0
        or getattr(llm, "supports_web_search", True) is False
    ):
        return []
    shot_info = {
        "section": payload.get("section"),
        "narration": payload.get("narration"),
        "card": payload.get("card"),
        "scene": (payload.get("continuity") or {}).get("scene"),
        "style": (payload.get("style") or {}).get("name"),
    }
    existing_source = existing_images if existing_images is not None else []
    existing = [
        {
            "image_url": item.get("image_url"),
            "title": item.get("title"),
            "source_url": item.get("source_url"),
        }
        for item in existing_source
        if isinstance(item, dict) and item.get("image_url")
    ]
    user_prompt = load_prompt(
        "web_images.md",
        title=str(context.get("title") or ""),
        topic=str(context.get("topic") or ""),
        summary=str(context.get("summary") or ""),
        shot_json=json.dumps(shot_info, ensure_ascii=False, indent=2),
        existing_json=(
            json.dumps(existing, ensure_ascii=False, indent=2) if existing else "无"
        ),
        instruction=instruction or "无",
        max_images=str(max_images),
    )
    system = "你是 Roxy Pipeline 的联网素材检索员。只返回一个 JSON 对象，不要 Markdown 或解释。"
    raw = await chat(system, user_prompt, max_tokens=4096, timeout_s=timeout_s)
    if not isinstance(raw, dict) or not raw.get("needed"):
        return []
    images = raw.get("images")
    if not isinstance(images, list):
        return []

    fetch = fetch_image or fetch_web_image
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in images:
        if len(entries) >= max_images:
            break
        if not isinstance(item, dict):
            continue
        image_url = str(item.get("image_url") or "").strip()
        if not image_url.startswith(("http://", "https://")) or image_url in seen:
            continue
        seen.add(image_url)
        try:
            raw_bytes = await fetch(image_url, timeout_s=30.0)
            norm_bytes, suffix, width, height = await asyncio.to_thread(
                normalize_web_image, raw_bytes
            )
            rel, checksum, static_file = await asyncio.to_thread(
                _write_web_file, norm_bytes, suffix, workdir
            )
        except Exception as exc:
            logger.warning("web image skipped url=%s: %s", image_url, exc)
            continue
        entries.append(
            {
                "static_file": static_file,
                "path": rel,
                "checksum": checksum,
                "image_url": image_url,
                "source_url": str(item.get("source_url") or "").strip(),
                "title": str(item.get("title") or "").strip()[:200],
                "site": str(item.get("site") or "").strip()[:100],
                "license": str(item.get("license") or "").strip()[:100],
                "description": str(item.get("description") or "").strip()[:300],
                "width": width,
                "height": height,
            }
        )
    return entries


def load_web_index(workdir: Path) -> dict[str, list[dict[str, Any]]]:
    path = workdir / WEB_INDEX_NAME
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        logger.warning("failed to read %s", path, exc_info=True)
        return {}
    if not isinstance(data, dict):
        return {}
    return {
        str(shot_id): [entry for entry in entries if isinstance(entry, dict)]
        for shot_id, entries in data.items()
        if isinstance(entries, list)
    }


def save_web_index(workdir: Path, index: dict[str, list[dict[str, Any]]]) -> None:
    path = workdir / WEB_INDEX_NAME
    path.write_text(
        json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def restore_web_images(
    workdir: Path, entries: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    public = workdir / "public" / "assets"
    public.mkdir(parents=True, exist_ok=True)
    restored: list[dict[str, Any]] = []
    for entry in entries:
        rel = str(entry.get("path") or "").strip()
        if not rel:
            continue
        source = storage_paths.resolve_project_path(rel)
        if not source.is_file():
            continue
        checksum = str(entry.get("checksum") or "") or sha256_file(source)
        suffix = source.suffix.lower() or ".png"
        static_name = f"{checksum[:16]}{suffix}"
        target = public / static_name
        if not target.exists() or sha256_file(target) != checksum:
            shutil.copy2(source, target)
        item = dict(entry)
        item["static_file"] = f"assets/{static_name}"
        item["checksum"] = checksum
        restored.append(item)
    return restored


def attach_web_images(
    payload: dict[str, Any],
    entries: list[dict[str, Any]],
    *,
    replace: bool = False,
) -> None:
    if replace:
        payload.pop("web_images", None)
        payload["assets"] = [
            asset
            for asset in (payload.get("assets") or [])
            if asset.get("kind") != "web_image"
        ]
    if not entries:
        payload.pop("web_images", None)
        return
    payload["web_images"] = [
        {
            "static_file": entry.get("static_file"),
            "title": entry.get("title", ""),
            "description": entry.get("description", ""),
            "site": entry.get("site", ""),
            "license": entry.get("license", ""),
            "source_url": entry.get("source_url", ""),
        }
        for entry in entries
    ]
    assets = list(payload.get("assets") or [])
    existing = {asset.get("static_file") for asset in assets}
    for entry in entries:
        static_file = str(entry.get("static_file") or "")
        if not static_file or static_file in existing:
            continue
        assets.append(
            {
                "source": entry.get("path", ""),
                "static_file": static_file,
                "checksum": entry.get("checksum", ""),
                "kind": "web_image",
                "title": entry.get("title", ""),
                "description": entry.get("description", ""),
                "site": entry.get("site", ""),
                "license": entry.get("license", ""),
                "source_url": entry.get("source_url", ""),
            }
        )
        existing.add(static_file)
    payload["assets"] = assets


async def persist_web_image_assets(
    session: AsyncSession,
    entries_by_shot: dict[str, list[dict[str, Any]]],
    *,
    episode_id: str,
    model: str,
) -> None:
    seen_checksums: set[str] = set()
    for shot_id, entries in entries_by_shot.items():
        for entry in entries:
            checksum = str(entry.get("checksum") or "")
            if checksum and checksum in seen_checksums:
                continue
            if checksum:
                seen_checksums.add(checksum)
            source = storage_paths.resolve_project_path(str(entry.get("path") or ""))
            if not source.is_file():
                continue
            image_url = str(entry.get("image_url") or "")
            reuse_key = (
                "web:" + hashlib.sha1(image_url.encode("utf-8")).hexdigest()
            )[:190]
            existing = await session.scalar(
                select(Asset).where(Asset.reuse_key == reuse_key)
            )
            if existing is not None and existing.status == AssetStatus.REJECTED:
                continue
            try:
                asset = await ingest_asset(
                    session,
                    source,
                    asset_type=AssetType.WEB_IMAGE,
                    name=(str(entry.get("title") or "").strip() or "网络图片")[:200],
                    reuse_key=reuse_key,
                    source="web_search",
                    status=AssetStatus.CANDIDATE,
                    copy=False,
                    provider="deepseek_web_search",
                    model=model,
                    prompt=str(entry.get("description") or "") or None,
                    reference=str(entry.get("source_url") or image_url) or None,
                    tags=["web_search", f"episode:{episode_id}", f"shot:{shot_id}"],
                    meta={
                        "image_url": image_url,
                        "source_url": entry.get("source_url", ""),
                        "site": entry.get("site", ""),
                        "license": entry.get("license", ""),
                        "description": entry.get("description", ""),
                        "width": entry.get("width"),
                        "height": entry.get("height"),
                        "episode_id": episode_id,
                        "shot_id": shot_id,
                    },
                )
            except Exception:
                logger.exception("failed to persist web image asset url=%s", image_url)
                continue
            entry["asset_id"] = asset.id
