from __future__ import annotations

import base64
import io
import json
import shutil
import uuid
import zipfile
from pathlib import Path

from app.assets.store import ingest_asset
from app.core.config import get_settings
from app.models.core import Asset, AssetStatus, AssetType

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _asset_root(name: str) -> Path:
    return PROJECT_ROOT / "tmp" / f"{name}_{uuid.uuid4().hex}"


class FakePromptLLM:
    async def chat_json(self, system, user, *, temperature=0.6, max_tokens=600):
        return {"prompt": "a glowing blue prism, transparent background, flat illustration"}


async def test_upload_asset(client, tmp_path, monkeypatch):
    settings = get_settings()
    asset_root = _asset_root("upload_assets")
    monkeypatch.setattr(settings, "asset_root", str(asset_root))
    monkeypatch.setattr(settings, "asset_agent_tmp_dir", str(tmp_path / "uploads"))
    data = (PROJECT_ROOT / "character_packs/placeholder/background.png").read_bytes()
    try:
        response = await client.post(
            "/api/v1/assets/upload",
            json={
                "filename": "custom-prop.png",
                "data_base64": base64.b64encode(data).decode("ascii"),
                "asset_type": "prop",
            },
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["status"] == "APPROVED"
        assert body["type"] == "prop"
        assert (PROJECT_ROOT / body["path"]).is_file()
    finally:
        shutil.rmtree(asset_root, ignore_errors=True)


async def test_image_prompt_uses_llm(client, monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.assets.build_llm", lambda: FakePromptLLM()
    )
    response = await client.post(
        "/api/v1/assets/image-prompt",
        json={"description": "蓝色发光三棱镜"},
    )
    assert response.status_code == 200, response.text
    assert "prism" in response.json()["prompt"]


async def test_seedream_mock_generates_candidate(client, tmp_path, monkeypatch):
    settings = get_settings()
    asset_root = _asset_root("seedream_assets")
    monkeypatch.setattr(settings, "asset_root", str(asset_root))
    monkeypatch.setattr(settings, "asset_agent_tmp_dir", str(tmp_path / "seedream"))
    monkeypatch.setattr(settings, "image_provider", "mock")
    try:
        response = await client.post(
            "/api/v1/assets/seedream",
            json={"prompt": "test prism", "size": "64x64", "count": 1},
        )
        assert response.status_code == 200, response.text
        assets = response.json()["assets"]
        assert len(assets) == 1
        assert assets[0]["status"] == "CANDIDATE"
        assert (PROJECT_ROOT / assets[0]["path"]).is_file()
    finally:
        shutil.rmtree(asset_root, ignore_errors=True)


async def test_asset_file_route_serves_project_image(client):
    response = await client.get(
        "/api/v1/assets/file",
        params={"path": "character_packs/placeholder/background.png"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/png")


async def test_asset_file_route_rejects_escape(client):
    response = await client.get(
        "/api/v1/assets/file", params={"path": "../secret.png"}
    )
    assert response.status_code == 404


async def test_delete_asset_removes_record_and_managed_file(
    client, tmp_path, monkeypatch
):
    settings = get_settings()
    asset_root = _asset_root("delete_assets")
    monkeypatch.setattr(settings, "asset_root", str(asset_root))
    monkeypatch.setattr(settings, "asset_agent_tmp_dir", str(tmp_path / "uploads"))
    data = (PROJECT_ROOT / "character_packs/placeholder/background.png").read_bytes()
    try:
        response = await client.post(
            "/api/v1/assets/upload",
            json={
                "filename": "custom-prop.png",
                "data_base64": base64.b64encode(data).decode("ascii"),
                "asset_type": "prop",
            },
        )
        assert response.status_code == 200, response.text
        body = response.json()
        stored = PROJECT_ROOT / body["path"]
        assert stored.is_file()

        deleted = await client.delete(f"/api/v1/assets/{body['id']}")
        assert deleted.status_code == 204
        assert not stored.exists()
        missing = await client.get(f"/api/v1/assets/{body['id']}")
        assert missing.status_code == 404
        assert (await client.delete(f"/api/v1/assets/{body['id']}")).status_code == 404
    finally:
        shutil.rmtree(asset_root, ignore_errors=True)


async def test_delete_asset_keeps_shared_file_and_external_character_file(
    client, session, monkeypatch
):
    settings = get_settings()
    asset_root = _asset_root("delete_shared")
    monkeypatch.setattr(settings, "asset_root", str(asset_root))
    source = PROJECT_ROOT / "character_packs/placeholder/background.png"
    try:
        first = await ingest_asset(
            session,
            source,
            asset_type=AssetType.BACKGROUND,
            name="shared-a",
            reuse_key="test:shared:a",
            root=asset_root,
        )
        second = await ingest_asset(
            session,
            source,
            asset_type=AssetType.BACKGROUND,
            name="shared-b",
            reuse_key="test:shared:b",
            root=asset_root,
        )
        character = await ingest_asset(
            session,
            source,
            asset_type=AssetType.CHARACTER,
            name="placeholder-char",
            reuse_key="test:char",
            copy=False,
            root=asset_root,
        )
        await session.commit()
        stored = PROJECT_ROOT / first.path
        assert second.path == first.path
        assert stored.is_file()

        assert (await client.delete(f"/api/v1/assets/{first.id}")).status_code == 204
        assert stored.is_file()
        assert (await client.get(f"/api/v1/assets/{second.id}")).status_code == 200

        assert (await client.delete(f"/api/v1/assets/{second.id}")).status_code == 204
        assert not stored.exists()

        char_path = PROJECT_ROOT / character.path
        assert char_path.is_file()
        assert (await client.delete(f"/api/v1/assets/{character.id}")).status_code == 204
        assert char_path.is_file()
    finally:
        shutil.rmtree(asset_root, ignore_errors=True)


async def test_download_and_export_assets(client, session, monkeypatch):
    settings = get_settings()
    asset_root = _asset_root("export_assets")
    monkeypatch.setattr(settings, "asset_root", str(asset_root))
    source = PROJECT_ROOT / "character_packs/placeholder/background.png"
    data = source.read_bytes()
    try:
        managed = await ingest_asset(
            session,
            source,
            asset_type=AssetType.PROP,
            name='managed/a:b*prop',
            reuse_key="test:export:managed",
            root=asset_root,
        )
        external = await ingest_asset(
            session,
            source,
            asset_type=AssetType.CHARACTER,
            name="external-char",
            reuse_key="test:export:external",
            copy=False,
            root=asset_root,
        )
        missing = Asset(
            type=AssetType.ICON,
            name="missing-icon",
            reuse_key="test:export:missing",
            path="data/assets/icon/does-not-exist.png",
            checksum="0" * 64,
            width=1,
            height=1,
            mime="image/png",
            status=AssetStatus.CANDIDATE,
        )
        session.add(missing)
        await session.commit()

        download = await client.get(f"/api/v1/assets/{managed.id}/download")
        assert download.status_code == 200
        assert download.content == data
        assert "attachment" in download.headers["content-disposition"]
        assert "managed_a_b_prop" in download.headers["content-disposition"]
        assert (await client.get(f"/api/v1/assets/{missing.id}/download")).status_code == 404

        response = await client.post(
            "/api/v1/assets/export",
            json={"ids": [managed.id, external.id, missing.id, "unknown-id"]},
        )
        assert response.status_code == 200, response.text
        assert response.headers["content-type"].startswith("application/zip")
        assert "attachment" in response.headers["content-disposition"]
        assert response.headers["x-exported-count"] == "2"
        assert response.headers["x-missing-count"] == "1"

        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            names = archive.namelist()
            image_names = [name for name in names if name.startswith("images/")]
            assert len(image_names) == 2
            assert all("managed_a_b_prop" in name or "external-char" in name for name in image_names)
            for name in image_names:
                assert archive.read(name) == data
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
            assert manifest["count"] == 3
            assert manifest["exported_files"] == 2
            by_id = {item["id"]: item for item in manifest["assets"]}
            assert by_id[managed.id]["exported_file"] in image_names
            assert by_id[external.id]["exported_file"] in image_names
            assert by_id[missing.id]["exported_file"] is None

        not_found = await client.post(
            "/api/v1/assets/export", json={"ids": ["unknown-id"]}
        )
        assert not_found.status_code == 404
    finally:
        shutil.rmtree(asset_root, ignore_errors=True)


async def test_import_exported_assets_roundtrip(client, session, monkeypatch):
    settings = get_settings()
    asset_root = _asset_root("import_assets")
    monkeypatch.setattr(settings, "asset_root", str(asset_root))
    source = PROJECT_ROOT / "character_packs/placeholder/background.png"
    data = source.read_bytes()
    try:
        managed = await ingest_asset(
            session,
            source,
            asset_type=AssetType.BACKGROUND,
            name="imported-bg",
            reuse_key="test:import:bg",
            source="seedream",
            status=AssetStatus.APPROVED,
            prompt="paper",
            tags=["paper"],
            meta={"license": "CC0"},
            root=asset_root,
        )
        external = await ingest_asset(
            session,
            source,
            asset_type=AssetType.CHARACTER,
            name="imported-char",
            reuse_key="test:import:char",
            copy=False,
            root=asset_root,
        )
        await session.commit()

        export_response = await client.post(
            "/api/v1/assets/export", json={"ids": [managed.id, external.id]}
        )
        assert export_response.status_code == 200, export_response.text
        zip_bytes = export_response.content
        assert (await client.delete(f"/api/v1/assets/{managed.id}")).status_code == 204
        assert (await client.delete(f"/api/v1/assets/{external.id}")).status_code == 204
        assert not (PROJECT_ROOT / managed.path).exists()

        imported = await client.post(
            "/api/v1/assets/import",
            content=zip_bytes,
            headers={"Content-Type": "application/zip"},
        )
        assert imported.status_code == 200, imported.text
        assert imported.json() == {
            "total": 2,
            "imported": 2,
            "skipped": 0,
            "failed": 0,
            "errors": [],
        }
        rows = (await client.get("/api/v1/assets")).json()
        by_key = {
            row["reuse_key"]: row
            for row in rows
            if row["reuse_key"].startswith("test:import:")
        }
        assert set(by_key) == {"test:import:bg", "test:import:char"}
        bg = by_key["test:import:bg"]
        assert bg["name"] == "imported-bg"
        assert bg["status"] == "APPROVED"
        assert bg["source"] == "seedream"
        assert bg["prompt"] == "paper"
        assert bg["tags"] == ["paper"]
        assert bg["meta"] == {"license": "CC0"}
        restored_path = PROJECT_ROOT / bg["path"]
        assert restored_path.is_file()
        preview = await client.get("/api/v1/assets/file", params={"path": bg["path"]})
        assert preview.status_code == 200
        assert preview.content == data
        assert (PROJECT_ROOT / by_key["test:import:char"]["path"]).is_file()

        again = await client.post(
            "/api/v1/assets/import",
            content=zip_bytes,
            headers={"Content-Type": "application/zip"},
        )
        assert again.status_code == 200
        assert again.json()["imported"] == 0
        assert again.json()["skipped"] == 2
    finally:
        shutil.rmtree(asset_root, ignore_errors=True)


async def test_import_zip_handles_invalid_entries(client, monkeypatch):
    settings = get_settings()
    asset_root = _asset_root("import_invalid")
    monkeypatch.setattr(settings, "asset_root", str(asset_root))
    source = PROJECT_ROOT / "character_packs/placeholder/background.png"
    try:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as archive:
            archive.writestr("images/bad.png", b"not an image")
            archive.writestr("images/ok.png", source.read_bytes())
            archive.writestr(
                "manifest.json",
                json.dumps(
                    {
                        "assets": [
                            {
                                "type": "prop",
                                "name": "bad-img",
                                "reuse_key": "test:bad-img",
                                "exported_file": "images/bad.png",
                            },
                            {
                                "type": "prop",
                                "name": "missing-ref",
                                "reuse_key": "test:missing-ref",
                                "exported_file": "images/not-there.png",
                            },
                            {
                                "type": "prop",
                                "name": "ok-prop",
                                "reuse_key": "test:ok-prop",
                                "exported_file": "images/ok.png",
                            },
                            {
                                "type": "prop",
                                "name": "no-file",
                                "reuse_key": "test:no-file",
                                "exported_file": None,
                            },
                        ]
                    }
                ),
            )
        response = await client.post(
            "/api/v1/assets/import",
            content=buf.getvalue(),
            headers={"Content-Type": "application/zip"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["total"] == 4
        assert body["imported"] == 1
        assert body["skipped"] == 0
        assert body["failed"] == 3
        assert any("bad-img" in error for error in body["errors"])
        assert any("missing-ref" in error for error in body["errors"])
        assert any("no-file" in error for error in body["errors"])
        rows = (await client.get("/api/v1/assets")).json()
        assert any(row["reuse_key"] == "test:ok-prop" for row in rows)

        bad_zip = await client.post(
            "/api/v1/assets/import",
            content=b"not-zip",
            headers={"Content-Type": "application/zip"},
        )
        assert bad_zip.status_code == 422

        no_manifest = io.BytesIO()
        with zipfile.ZipFile(no_manifest, "w") as archive:
            archive.writestr("images/a.png", source.read_bytes())
        missing_manifest = await client.post(
            "/api/v1/assets/import",
            content=no_manifest.getvalue(),
            headers={"Content-Type": "application/zip"},
        )
        assert missing_manifest.status_code == 422
    finally:
        shutil.rmtree(asset_root, ignore_errors=True)
