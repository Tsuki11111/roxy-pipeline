"""图像生成 Provider（Seedream / OpenAI 兼容 / Mock）。"""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Protocol

import httpx
from PIL import Image, ImageDraw

from app.core.config import get_settings, normalize_provider_id


class ImageGenError(RuntimeError):
    pass


class ImageProvider(Protocol):
    async def generate(self, prompt: str, out_path: Path, size: str) -> Path:
        ...


async def _save_payload_image(
    client: httpx.AsyncClient,
    payload: dict,
    out_path: Path,
    label: str,
) -> Path:
    item = (payload.get("data") or [{}])[0]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if item.get("url"):
        image_response = await client.get(item["url"])
        if image_response.status_code >= 400:
            raise ImageGenError(
                f"{label} image download HTTP {image_response.status_code}"
            )
        out_path.write_bytes(image_response.content)
    elif item.get("b64_json"):
        encoded = str(item["b64_json"])
        out_path.write_bytes(base64.b64decode(encoded.split(",", 1)[-1]))
    else:
        raise ImageGenError(
            f"{label} returned no image: "
            + json.dumps(item, ensure_ascii=False)[:400]
        )
    with Image.open(out_path) as image:
        image.verify()
    return out_path


class SeedreamProvider:
    provider_name = "volcengine"
    label = "Seedream"

    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.ark_api_key
        self.base_url = settings.ark_base_url.rstrip("/")
        self.model = settings.ark_image_model
        self.timeout_s = 240.0

    async def generate(self, prompt: str, out_path: Path, size: str) -> Path:
        if not self.api_key:
            raise ImageGenError("ARK_API_KEY 未配置")
        body = {
            "model": self.model,
            "prompt": prompt,
            "size": size,
            "output_format": "png",
            "response_format": "url",
            "watermark": False,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            response = await client.post(
                f"{self.base_url}/images/generations", headers=headers, json=body
            )
            if response.status_code >= 400:
                raise ImageGenError(
                    f"Seedream HTTP {response.status_code}: {response.text[:500]}"
                )
            return await _save_payload_image(
                client, response.json(), out_path, self.label
            )


class OpenAICompatibleImageProvider:
    provider_name = "openai_compatible"
    label = "图像服务"

    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = (settings.custom_image_api_key or "").strip()
        self.base_url = settings.custom_image_base_url.strip().rstrip("/")
        self.model = settings.custom_image_model.strip()
        self.timeout_s = 240.0

    async def generate(self, prompt: str, out_path: Path, size: str) -> Path:
        if not self.base_url:
            raise ImageGenError("CUSTOM_IMAGE_BASE_URL 未配置")
        if not self.model:
            raise ImageGenError("CUSTOM_IMAGE_MODEL 未配置")
        body = {"model": self.model, "prompt": prompt, "size": size}
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            response = await client.post(
                f"{self.base_url}/images/generations", headers=headers, json=body
            )
            if response.status_code >= 400:
                raise ImageGenError(
                    f"{self.label} HTTP {response.status_code}: {response.text[:500]}"
                )
            return await _save_payload_image(
                client, response.json(), out_path, self.label
            )


class MockImageProvider:
    """Deterministic local placeholder used when IMAGE_PROVIDER=mock."""

    provider_name = "mock"
    model = "mock"

    async def generate(self, prompt: str, out_path: Path, size: str) -> Path:
        try:
            width, height = (int(part) for part in size.lower().split("x", 1))
        except ValueError as exc:
            raise ImageGenError(f"invalid size: {size}") from exc
        out_path.parent.mkdir(parents=True, exist_ok=True)
        image = Image.new("RGB", (width, height), (232, 224, 206))
        draw = ImageDraw.Draw(image)
        draw.ellipse(
            (width * 0.25, height * 0.25, width * 0.75, height * 0.75),
            fill=(180, 150, 110),
            outline=(60, 50, 40),
            width=max(2, width // 200),
        )
        image.save(out_path, format="PNG")
        return out_path


def build_image_provider() -> ImageProvider:
    settings = get_settings()
    provider = normalize_provider_id(settings.image_provider)
    if provider == "mock":
        return MockImageProvider()
    if provider == "ark":
        return SeedreamProvider()
    if provider == "openai_compatible":
        return OpenAICompatibleImageProvider()
    raise ImageGenError(f"unsupported IMAGE_PROVIDER: {settings.image_provider}")
