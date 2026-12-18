"""资产库 API：上传、审批、生成与文件访问。"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import mimetypes
import re
import tempfile
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.asset.service import AssetAgentError, generate_assets_from_text
from app.assets.store import asset_path, ingest_asset
from app.core.config import (
    active_image_model,
    active_image_provider_label,
    get_settings,
)
from app.db.session import get_session
from app.models.core import Asset, AssetStatus, AssetType
from app.providers.imagegen import ImageGenError, build_image_provider
from app.providers.llm import LLMError, build_llm
from app.storage.assets import image_info, sha256_file
from app.storage.paths import PROJECT_ROOT
from app.schemas.core import (
    AssetAgentItem,
    AssetExportRequest,
    AssetGenerateRequest,
    AssetGenerateResponse,
    AssetImportItem,
    AssetImportResult,
    AssetRead,
    AssetUploadRequest,
    ImagePromptRead,
    ImagePromptRequest,
    SeedreamGenerateRequest,
    SeedreamGenerateResponse,
)

router = APIRouter(prefix="/api/v1/assets", tags=["assets"])

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
IMPORT_MAX_ZIP_BYTES = 200 * 1024 * 1024
IMPORT_MAX_IMAGE_BYTES = 50 * 1024 * 1024
IMPORT_MAX_TOTAL_BYTES = 300 * 1024 * 1024
IMPORT_MAX_ITEMS = 500


def _asset_root() -> Path:
    root = Path(get_settings().asset_root).expanduser()
    if not root.is_absolute():
        root = PROJECT_ROOT / root
    return root.resolve()


def _safe_export_name(name: str, fallback: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", name).strip(" .")
    cleaned = re.sub(r"\s+", " ", cleaned)[:60].strip()
    return cleaned or fallback


@router.get("", response_model=list[AssetRead])
async def list_assets(
    asset_type: AssetType | None = Query(default=None, alias="type"),
    status: AssetStatus | None = None,
    tag: str | None = None,
    reuse_key: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
) -> list[Asset]:
    stmt = select(Asset).order_by(Asset.created_at.desc()).limit(limit)
    if asset_type is not None:
        stmt = stmt.where(Asset.type == asset_type)
    if status is not None:
        stmt = stmt.where(Asset.status == status)
    if reuse_key is not None:
        stmt = stmt.where(Asset.reuse_key == reuse_key)
    result = await session.scalars(stmt)
    assets = list(result)
    if tag:
        assets = [asset for asset in assets if tag in (asset.tags or [])]
    return assets


@router.post("/generate", response_model=AssetGenerateResponse)
async def generate_assets(
    payload: AssetGenerateRequest,
    session: AsyncSession = Depends(get_session),
) -> AssetGenerateResponse:
    try:
        result = await generate_assets_from_text(
            session,
            payload.text,
            asset_type=payload.asset_type,
            count=payload.count,
            auto_approve=payload.auto_approve,
            force=payload.force,
        )
    except AssetAgentError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (ImageGenError, LLMError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    await session.commit()
    return AssetGenerateResponse(
        text=result["text"],
        plans=result["plans"],
        items=[
            AssetAgentItem(
                status=item["status"],
                asset=AssetRead.model_validate(item["asset"]),
            )
            for item in result["items"]
        ],
    )


@router.get("/file")
async def get_asset_file(path: str = Query(min_length=1)) -> FileResponse:
    candidate = (PROJECT_ROOT / path).resolve()
    if not candidate.is_relative_to(PROJECT_ROOT) or not candidate.is_file():
        raise HTTPException(status_code=404, detail="asset file not found")
    if candidate.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(status_code=404, detail="asset file not found")
    media_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
    return FileResponse(
        candidate,
        media_type=media_type,
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.post("/upload", response_model=AssetRead)
async def upload_asset(
    payload: AssetUploadRequest,
    session: AsyncSession = Depends(get_session),
) -> Asset:
    raw = payload.data_base64.split(",", 1)[-1]
    try:
        data = base64.b64decode(raw, validate=True)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="invalid base64 image") from exc
    if not data or len(data) > 20 * 1024 * 1024:
        raise HTTPException(status_code=422, detail="image must be under 20MB")

    suffix = Path(payload.filename).suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(status_code=422, detail="unsupported image type")
    checksum = hashlib.sha256(data).hexdigest()
    tmp_dir = Path(get_settings().asset_agent_tmp_dir).resolve() / "uploads"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"{checksum[:16]}{suffix}"
    tmp_path.write_bytes(data)
    try:
        asset = await ingest_asset(
            session,
            tmp_path,
            asset_type=payload.asset_type,
            name=payload.name or Path(payload.filename).stem,
            reuse_key=f"upload:{checksum[:16]}",
            source="upload",
            status=AssetStatus.APPROVED,
            meta={"original_filename": payload.filename},
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"invalid image: {exc}") from exc
    finally:
        tmp_path.unlink(missing_ok=True)
    await session.commit()
    await session.refresh(asset)
    return asset


PROMPT_WRITER_SYSTEM = (
    "你是科普视频素材的生图提示词写手。把用户的中文描述改写成适合 Seedream 的"
    "单张素材提示词：主体明确、构图和视角清楚、光线和风格具体；"
    "默认使用纯白背景，便于后期叠加到视频；"
    "不要出现文字、字幕、水印、边框或多个主体；"
    "不要生成已有版权角色或模仿具体画师；洛琪希等角色由用户提供，不在此生成。"
    '只输出 JSON：{"prompt":"最终提示词"}'
)


@router.post("/image-prompt", response_model=ImagePromptRead)
async def write_image_prompt(payload: ImagePromptRequest) -> ImagePromptRead:
    try:
        raw = await build_llm().chat_json(
            PROMPT_WRITER_SYSTEM,
            payload.description,
            temperature=0.6,
            max_tokens=600,
        )
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    prompt = str(raw.get("prompt", "")).strip()
    if not prompt:
        raise HTTPException(status_code=502, detail="prompt writer returned empty prompt")
    return ImagePromptRead(prompt=prompt)


@router.post("/seedream", response_model=SeedreamGenerateResponse)
async def generate_seedream_assets(
    payload: SeedreamGenerateRequest,
    session: AsyncSession = Depends(get_session),
) -> SeedreamGenerateResponse:
    settings = get_settings()
    provider = build_image_provider()
    out_dir = Path(settings.asset_agent_tmp_dir).resolve() / "seedream"
    out_dir.mkdir(parents=True, exist_ok=True)
    assets: list[Asset] = []
    for index in range(payload.count):
        out_path = out_dir / f"{uuid.uuid4().hex}.png"
        try:
            await provider.generate(payload.prompt, out_path, payload.size)
        except ImageGenError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        checksum = sha256_file(out_path)
        asset = await ingest_asset(
            session,
            out_path,
            asset_type=AssetType.PROP,
            name=f"Seedream 素材 {index + 1}",
            reuse_key=f"seedream:{checksum[:16]}",
            source="seedream",
            status=AssetStatus.CANDIDATE,
            provider=getattr(
                provider, "provider_name", active_image_provider_label(settings)
            ),
            model=getattr(provider, "model", active_image_model(settings)),
            prompt=payload.prompt,
            meta={"size": payload.size},
        )
        out_path.unlink(missing_ok=True)
        assets.append(asset)
    await session.commit()
    for asset in assets:
        await session.refresh(asset)
    return SeedreamGenerateResponse(
        prompt=payload.prompt,
        size=payload.size,
        assets=[AssetRead.model_validate(asset) for asset in assets],
    )


@router.post("/export")
async def export_assets(
    payload: AssetExportRequest,
    session: AsyncSession = Depends(get_session),
) -> StreamingResponse:
    unique_ids = list(dict.fromkeys(payload.ids))
    rows = list(await session.scalars(select(Asset).where(Asset.id.in_(unique_ids))))
    by_id = {asset.id: asset for asset in rows}
    assets = [by_id[asset_id] for asset_id in unique_ids if asset_id in by_id]
    if not assets:
        raise HTTPException(status_code=404, detail="assets not found")

    spooled = tempfile.SpooledTemporaryFile(max_size=32 * 1024 * 1024)
    manifest_assets: list[dict] = []
    with zipfile.ZipFile(spooled, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for index, asset in enumerate(assets, start=1):
            source = asset_path(asset)
            suffix = source.suffix.lower()
            if suffix not in IMAGE_SUFFIXES:
                suffix = ".png"
            exported_file: str | None = None
            if source.is_file() and source.is_relative_to(PROJECT_ROOT):
                safe_name = _safe_export_name(asset.name, f"asset_{asset.id[:8]}")
                entry_name = (
                    f"images/{index:03d}_{asset.type.value}_{safe_name}_{asset.id[:8]}{suffix}"
                )
                archive.write(source, entry_name, compress_type=zipfile.ZIP_STORED)
                exported_file = entry_name
            item = AssetRead.model_validate(asset).model_dump(mode="json")
            item["exported_file"] = exported_file
            manifest_assets.append(item)
        exported_count = sum(1 for item in manifest_assets if item["exported_file"])
        manifest = {
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "count": len(assets),
            "exported_files": exported_count,
            "assets": manifest_assets,
        }
        archive.writestr(
            "manifest.json",
            json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
        )
    size = spooled.tell()
    spooled.seek(0)
    filename = f"roxy-assets-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip"

    def stream():
        try:
            while chunk := spooled.read(1024 * 1024):
                yield chunk
        finally:
            spooled.close()

    return StreamingResponse(
        stream(),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(size),
            "X-Exported-Count": str(exported_count),
            "X-Missing-Count": str(len(assets) - exported_count),
        },
    )


@router.post("/import", response_model=AssetImportResult)
async def import_assets(
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> AssetImportResult:
    data = await request.body()
    if not data:
        raise HTTPException(status_code=422, detail="empty zip file")
    if len(data) > IMPORT_MAX_ZIP_BYTES:
        raise HTTPException(status_code=413, detail="zip file too large")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise HTTPException(status_code=422, detail="invalid zip file") from exc

    parsed: list[tuple[AssetImportItem, bytes | None, str | None]] = []
    with archive:
        names = set(archive.namelist())
        if "manifest.json" not in names:
            raise HTTPException(status_code=422, detail="zip missing manifest.json")
        manifest_info = archive.getinfo("manifest.json")
        if manifest_info.file_size > 5 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="manifest.json too large")
        try:
            manifest = json.loads(
                archive.read("manifest.json").decode("utf-8")
            )
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=422, detail="invalid manifest.json") from exc
        raw_items = manifest.get("assets") if isinstance(manifest, dict) else None
        if not isinstance(raw_items, list):
            raise HTTPException(status_code=422, detail="manifest missing assets list")
        if len(raw_items) > IMPORT_MAX_ITEMS:
            raise HTTPException(
                status_code=422,
                detail=f"too many assets in zip (max {IMPORT_MAX_ITEMS})",
            )
        total_bytes = 0
        for index, raw in enumerate(raw_items):
            try:
                item = AssetImportItem.model_validate(raw)
            except ValidationError as exc:
                raise HTTPException(
                    status_code=422,
                    detail=f"invalid manifest asset at index {index}",
                ) from exc
            payload: bytes | None = None
            read_error: str | None = None
            if not item.exported_file:
                read_error = "缺少导出文件"
            else:
                entry = item.exported_file.replace("\\", "/")
                entry_path = PurePosixPath(entry)
                if (
                    entry_path.is_absolute()
                    or ".." in entry_path.parts
                    or entry not in names
                ):
                    read_error = "导出文件不存在"
                elif entry_path.suffix.lower() not in IMAGE_SUFFIXES:
                    read_error = "不支持的图片格式"
                else:
                    info = archive.getinfo(entry)
                    if info.file_size > IMPORT_MAX_IMAGE_BYTES:
                        read_error = "图片文件过大"
                    else:
                        with archive.open(info) as handle:
                            payload = handle.read(IMPORT_MAX_IMAGE_BYTES + 1)
                        if len(payload) > IMPORT_MAX_IMAGE_BYTES:
                            payload = None
                            read_error = "图片文件过大"
                        else:
                            total_bytes += len(payload)
                            if total_bytes > IMPORT_MAX_TOTAL_BYTES:
                                raise HTTPException(
                                    status_code=413, detail="zip content too large"
                                )
            parsed.append((item, payload, read_error))

    errors: list[str] = []
    imported = 0
    skipped = 0
    failed = 0
    seen_keys: set[str] = set()
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_root = Path(tmp_dir)
        for index, (item, payload, read_error) in enumerate(parsed):
            if read_error or payload is None:
                failed += 1
                errors.append(f"{item.name}: {read_error or '读取失败'}")
                continue
            if item.reuse_key in seen_keys:
                skipped += 1
                continue
            existing = await session.scalar(
                select(Asset.id).where(Asset.reuse_key == item.reuse_key)
            )
            if existing is not None:
                skipped += 1
                continue
            suffix = PurePosixPath(item.exported_file or "").suffix.lower()
            tmp_path = tmp_root / f"{index:04d}{suffix}"
            tmp_path.write_bytes(payload)
            try:
                image_info(tmp_path)
                async with session.begin_nested():
                    await ingest_asset(
                        session,
                        tmp_path,
                        asset_type=item.type,
                        name=item.name,
                        reuse_key=item.reuse_key,
                        source=item.source,
                        status=item.status,
                        copy=True,
                        provider=item.provider,
                        model=item.model,
                        prompt=item.prompt,
                        seed=item.seed,
                        reference=item.reference,
                        tags=item.tags,
                        meta=item.meta,
                    )
            except Exception as exc:
                failed += 1
                errors.append(f"{item.name}: {str(exc)[:200]}")
                continue
            seen_keys.add(item.reuse_key)
            imported += 1
    await session.commit()
    if len(errors) > 20:
        errors = errors[:20] + [f"……其余 {len(errors) - 20} 条已省略"]
    return AssetImportResult(
        total=len(parsed),
        imported=imported,
        skipped=skipped,
        failed=failed,
        errors=errors,
    )


@router.get("/{asset_id}/download")
async def download_asset(
    asset_id: str,
    session: AsyncSession = Depends(get_session),
) -> FileResponse:
    asset = await session.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="asset not found")
    candidate = asset_path(asset)
    if not candidate.is_relative_to(PROJECT_ROOT) or not candidate.is_file():
        raise HTTPException(status_code=404, detail="asset file not found")
    if candidate.suffix.lower() not in IMAGE_SUFFIXES:
        raise HTTPException(status_code=404, detail="asset file not found")
    suffix = candidate.suffix.lower()
    safe_name = _safe_export_name(asset.name, f"asset_{asset.id[:8]}")
    filename = safe_name if safe_name.lower().endswith(suffix) else f"{safe_name}{suffix}"
    media_type = mimetypes.guess_type(candidate.name)[0] or asset.mime or "application/octet-stream"
    return FileResponse(candidate, media_type=media_type, filename=filename)


@router.get("/{asset_id}", response_model=AssetRead)
async def get_asset(
    asset_id: str,
    session: AsyncSession = Depends(get_session),
) -> Asset:
    asset = await session.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="asset not found")
    return asset


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_asset(
    asset_id: str,
    session: AsyncSession = Depends(get_session),
) -> Response:
    asset = await session.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="asset not found")
    candidate = asset_path(asset)
    remove_file = candidate.is_relative_to(_asset_root())
    if remove_file:
        other = await session.scalar(
            select(Asset.id)
            .where(Asset.path == asset.path, Asset.id != asset.id)
            .limit(1)
        )
        remove_file = other is None

    await session.delete(asset)
    await session.commit()
    if remove_file:
        try:
            candidate.unlink(missing_ok=True)
        except OSError:
            pass
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{asset_id}/approve", response_model=AssetRead)
async def approve_asset(
    asset_id: str,
    session: AsyncSession = Depends(get_session),
) -> Asset:
    asset = await session.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="asset not found")
    asset.status = AssetStatus.APPROVED
    await session.commit()
    await session.refresh(asset)
    return asset


@router.post("/{asset_id}/reject", response_model=AssetRead)
async def reject_asset(
    asset_id: str,
    session: AsyncSession = Depends(get_session),
) -> Asset:
    asset = await session.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="asset not found")
    asset.status = AssetStatus.REJECTED
    await session.commit()
    await session.refresh(asset)
    return asset


