from __future__ import annotations

import base64
import io
from pathlib import Path

import pytest
from PIL import Image

from app.agents.remotion.web_images import search_web_images_for_shot
from app.api.routes import model_config as model_config_route
from app.core import config as config_module
from app.core.config import (
    active_image_model,
    active_llm_model,
    clear_settings_cache,
    get_settings,
)
from app.providers.imagegen import (
    MockImageProvider,
    OpenAICompatibleImageProvider,
    SeedreamProvider,
    build_image_provider,
)
from app.providers.llm import build_llm

BASE_ENV = """# user comment
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-deepseek-secret-123456
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-flash
ARK_API_KEY=ark-secret-key-abcdef
ARK_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
ARK_MODEL_STRONG=doubao-seed-2-1-pro-260915
ARK_IMAGE_MODEL=doubao-seedream-5-0-pro-260628
IMAGE_PROVIDER=ark
UNRELATED=keep-me
"""


@pytest.fixture
def isolated_env(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text(BASE_ENV, encoding="utf-8")
    profiles = tmp_path / "model_profiles.json"
    monkeypatch.setattr(config_module, "ENV_FILE_PATH", env)
    monkeypatch.setattr(model_config_route, "PROFILES_FILE_PATH", profiles)
    clear_settings_cache()
    yield env, profiles
    clear_settings_cache()


def _set_env(env: Path, text: str) -> None:
    env.write_text(text, encoding="utf-8")
    clear_settings_cache()


async def test_get_model_config_lists_profiles_and_masks_keys(client, isolated_env):
    env, profiles = isolated_env
    response = await client.get("/api/v1/model-config")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["llm_provider"] == "deepseek"
    assert body["image_provider"] == "ark"
    assert body["tts_provider"] == "indextts2"
    assert body["web_search_available"] is True

    llm = body["llm_profiles"]
    assert [item["kind"] for item in llm] == ["deepseek", "ark"]
    assert [item["active"] for item in llm] == [True, False]
    assert llm[0]["id"] == "llm-deepseek"
    assert llm[0]["base_url"] == "https://api.deepseek.com"
    assert llm[0]["model"] == "deepseek-flash"
    assert llm[0]["api_key_set"] is True
    assert llm[0]["api_key_hint"] == "••••3456"
    assert llm[1]["api_key_hint"] == "••••cdef"

    image = body["image_profiles"]
    assert [item["kind"] for item in image] == ["ark"]
    assert image[0]["active"] is True
    assert image[0]["base_url"] == "https://ark.cn-beijing.volces.com/api/v3"
    assert image[0]["model"] == "doubao-seedream-5-0-pro-260628"
    assert image[0]["api_key_set"] is True
    assert image[0]["api_key_hint"] == "••••cdef"

    assert "sk-deepseek-secret" not in response.text
    assert "ark-secret-key" not in response.text
    assert not profiles.exists()


async def test_llm_profile_lifecycle(client, isolated_env):
    env, profiles = isolated_env
    before_env = env.read_text(encoding="utf-8")

    created = await client.post(
        "/api/v1/model-config/llm/profiles",
        json={
            "name": "本地网关",
            "kind": "openai_compatible",
            "base_url": "https://llm.example/v1",
            "model": "my-text-model",
            "api_key": "sk-custom-llm-9999",
        },
    )
    assert created.status_code == 200, created.text
    body = created.json()
    custom = next(item for item in body["llm_profiles"] if item["name"] == "本地网关")
    assert custom["active"] is False
    assert custom["api_key_set"] is True
    assert custom["api_key_hint"] == "••••9999"
    assert "sk-custom-llm-9999" not in created.text
    assert env.read_text(encoding="utf-8") == before_env
    assert profiles.exists()

    duplicated = await client.post(
        f"/api/v1/model-config/llm/profiles/{custom['id']}/duplicate"
    )
    assert duplicated.status_code == 200, duplicated.text
    dup = next(
        item
        for item in duplicated.json()["llm_profiles"]
        if item["name"] == "本地网关 副本"
    )
    assert dup["active"] is False
    assert dup["api_key_hint"] == "••••9999"

    updated = await client.put(
        f"/api/v1/model-config/llm/profiles/{custom['id']}",
        json={
            "name": "本地网关",
            "kind": "openai_compatible",
            "base_url": "https://llm.example/v1",
            "model": "my-text-model-v2",
            "api_key": None,
        },
    )
    assert updated.status_code == 200, updated.text
    custom = next(
        item for item in updated.json()["llm_profiles"] if item["id"] == custom["id"]
    )
    assert custom["model"] == "my-text-model-v2"
    assert custom["api_key_set"] is True
    assert "sk-custom-llm-9999" not in updated.text

    activated = await client.post(
        f"/api/v1/model-config/llm/profiles/{custom['id']}/activate"
    )
    assert activated.status_code == 200, activated.text
    body = activated.json()
    assert body["llm_provider"] == "openai_compatible"
    assert body["web_search_available"] is False
    assert [item["active"] for item in body["llm_profiles"]].count(True) == 1
    active = next(item for item in body["llm_profiles"] if item["active"])
    assert active["id"] == custom["id"]

    text = env.read_text(encoding="utf-8")
    assert "# user comment" in text
    assert "UNRELATED=keep-me" in text
    assert "LLM_PROVIDER=openai_compatible" in text
    assert "CUSTOM_LLM_BASE_URL=https://llm.example/v1" in text
    assert "CUSTOM_LLM_MODEL=my-text-model-v2" in text
    assert "CUSTOM_LLM_API_KEY=sk-custom-llm-9999" in text
    assert "DEEPSEEK_API_KEY=sk-deepseek-secret-123456" in text

    settings = get_settings()
    assert active_llm_model(settings) == "my-text-model-v2"
    llm = build_llm()
    assert llm.provider == "openai_compatible"
    assert llm.base_url == "https://llm.example/v1"
    assert llm.model == "my-text-model-v2"
    assert llm.api_key == "sk-custom-llm-9999"
    assert llm.supports_web_search is False

    blocked = await client.delete(
        f"/api/v1/model-config/llm/profiles/{custom['id']}"
    )
    assert blocked.status_code == 409
    removed = await client.delete(f"/api/v1/model-config/llm/profiles/{dup['id']}")
    assert removed.status_code == 200, removed.text
    assert all(item["id"] != dup["id"] for item in removed.json()["llm_profiles"])


async def test_profile_validation_without_touching_env(client, isolated_env):
    env, _ = isolated_env
    before = env.read_text(encoding="utf-8")
    cases = [
        {
            "name": "  ",
            "kind": "openai_compatible",
            "base_url": "https://x.example/v1",
            "model": "m",
        },
        {
            "name": "x",
            "kind": "openai_compatible",
            "base_url": "ftp://x.example/v1",
            "model": "m",
        },
        {
            "name": "x",
            "kind": "openai_compatible",
            "base_url": "https://x.example/v1",
            "model": "",
        },
        {
            "name": "x",
            "kind": "unknown",
            "base_url": "https://x.example/v1",
            "model": "m",
        },
    ]
    for payload in cases:
        response = await client.post("/api/v1/model-config/llm/profiles", json=payload)
        assert response.status_code == 422, payload

    response = await client.post(
        "/api/v1/model-config/image/profiles",
        json={
            "name": "x",
            "kind": "openai_compatible",
            "base_url": "",
            "model": "img",
        },
    )
    assert response.status_code == 422
    response = await client.post(
        "/api/v1/model-config/image/profiles",
        json={"name": "x", "kind": "ark", "base_url": "", "model": ""},
    )
    assert response.status_code == 422
    assert env.read_text(encoding="utf-8") == before


async def test_activation_rejects_incomplete_profile(client, isolated_env):
    env, _ = isolated_env
    _set_env(
        env,
        "LLM_PROVIDER=deepseek\n"
        "DEEPSEEK_API_KEY=k123456\n"
        "DEEPSEEK_BASE_URL=https://api.deepseek.com\n"
        "DEEPSEEK_MODEL=deepseek-flash\n"
        "ARK_BASE_URL=https://ark.example/api/v3\n"
        "ARK_MODEL_STRONG=\n"
        "ARK_IMAGE_MODEL=seedream\n"
        "IMAGE_PROVIDER=ark\n",
    )
    response = await client.post(
        "/api/v1/model-config/llm/profiles/llm-ark/activate"
    )
    assert response.status_code == 422
    assert "LLM_PROVIDER=deepseek" in env.read_text(encoding="utf-8")


async def test_image_profile_lifecycle(client, isolated_env):
    env, _ = isolated_env
    created = await client.post(
        "/api/v1/model-config/image/profiles",
        json={
            "name": "本地图像",
            "kind": "openai_compatible",
            "base_url": "http://img.local/v1",
            "model": "img-model",
            "api_key": "img-key-9999",
        },
    )
    assert created.status_code == 200, created.text
    body = created.json()
    custom = next(
        item for item in body["image_profiles"] if item["name"] == "本地图像"
    )
    assert custom["active"] is False
    assert "img-key-9999" not in created.text

    activated = await client.post(
        f"/api/v1/model-config/image/profiles/{custom['id']}/activate"
    )
    assert activated.status_code == 200, activated.text
    body = activated.json()
    assert body["image_provider"] == "openai_compatible"
    active = next(item for item in body["image_profiles"] if item["active"])
    assert active["id"] == custom["id"]
    text = env.read_text(encoding="utf-8")
    assert "IMAGE_PROVIDER=openai_compatible" in text
    assert "CUSTOM_IMAGE_BASE_URL=http://img.local/v1" in text
    assert "CUSTOM_IMAGE_MODEL=img-model" in text
    assert "CUSTOM_IMAGE_API_KEY=img-key-9999" in text
    assert "ARK_API_KEY=ark-secret-key-abcdef" in text
    assert "ARK_IMAGE_MODEL=doubao-seedream-5-0-pro-260628" in text
    settings = get_settings()
    assert active_image_model(settings) == "img-model"
    image = build_image_provider()
    assert isinstance(image, OpenAICompatibleImageProvider)
    assert image.api_key == "img-key-9999"

    mock_created = await client.post(
        "/api/v1/model-config/image/profiles",
        json={
            "name": "离线占位",
            "kind": "mock",
            "base_url": "https://ignored.example/v1",
            "model": "ignored",
            "api_key": "ignored-key",
        },
    )
    assert mock_created.status_code == 200, mock_created.text
    mock = next(
        item for item in mock_created.json()["image_profiles"] if item["name"] == "离线占位"
    )
    assert mock["base_url"] == ""
    assert mock["model"] == "mock"
    assert mock["api_key_set"] is False
    mock_activated = await client.post(
        f"/api/v1/model-config/image/profiles/{mock['id']}/activate"
    )
    assert mock_activated.status_code == 200, mock_activated.text
    assert mock_activated.json()["image_provider"] == "mock"
    assert "IMAGE_PROVIDER=mock" in env.read_text(encoding="utf-8")
    assert isinstance(build_image_provider(), MockImageProvider)

    ark_activated = await client.post(
        "/api/v1/model-config/image/profiles/image-ark/activate"
    )
    assert ark_activated.status_code == 200, ark_activated.text
    body = ark_activated.json()
    assert body["image_provider"] == "ark"
    ark = next(item for item in body["image_profiles"] if item["active"])
    assert ark["kind"] == "ark"
    assert ark["base_url"] == "https://ark.cn-beijing.volces.com/api/v3"
    assert ark["api_key_hint"] == "••••cdef"
    text = env.read_text(encoding="utf-8")
    assert "IMAGE_PROVIDER=ark" in text
    assert "ARK_IMAGE_MODEL=doubao-seedream-5-0-pro-260628" in text
    assert "ARK_API_KEY=ark-secret-key-abcdef" in text
    assert isinstance(build_image_provider(), SeedreamProvider)


async def test_image_ark_edit_keeps_shared_credentials(client, isolated_env):
    env, _ = isolated_env
    response = await client.put(
        "/api/v1/model-config/image/profiles/image-ark",
        json={
            "name": "Seedream 5.0",
            "kind": "ark",
            "base_url": "",
            "model": "seedream-new",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    ark = next(item for item in body["image_profiles"] if item["id"] == "image-ark")
    assert ark["name"] == "Seedream 5.0"
    assert ark["model"] == "seedream-new"
    assert ark["base_url"] == "https://ark.cn-beijing.volces.com/api/v3"
    assert ark["api_key_hint"] == "••••cdef"
    text = env.read_text(encoding="utf-8")
    assert "IMAGE_PROVIDER=ark" in text
    assert "ARK_IMAGE_MODEL=seedream-new" in text
    assert "ARK_API_KEY=ark-secret-key-abcdef" in text
    assert "UNRELATED=keep-me" in text


async def test_env_change_reflects_active_profile(client, isolated_env):
    env, _ = isolated_env
    _set_env(env, BASE_ENV.replace("LLM_PROVIDER=deepseek", "LLM_PROVIDER=ark"))
    response = await client.get("/api/v1/model-config")
    assert response.status_code == 200
    body = response.json()
    assert body["llm_provider"] == "ark"
    assert body["web_search_available"] is False
    active = next(item for item in body["llm_profiles"] if item["active"])
    assert active["kind"] == "ark"
    assert active["id"] == "llm-ark"


def test_build_llm_ark_provider_and_image_provider(isolated_env):
    env, _ = isolated_env
    _set_env(
        env,
        "LLM_PROVIDER=ark\n"
        "ARK_API_KEY=ark-key\n"
        "ARK_BASE_URL=https://ark.example/api/v3/\n"
        "ARK_MODEL_STRONG=doubao-pro\n"
        "IMAGE_PROVIDER=ark\n"
        "ARK_IMAGE_MODEL=seedream-model\n",
    )
    settings = get_settings()
    assert active_llm_model(settings) == "doubao-pro"
    assert active_image_model(settings) == "seedream-model"
    llm = build_llm()
    assert llm.provider == "ark"
    assert llm.base_url == "https://ark.example/api/v3"
    assert llm.model == "doubao-pro"
    assert llm.api_key == "ark-key"
    assert llm._thinking_param() == {}
    assert llm.supports_web_search is False
    image = build_image_provider()
    assert isinstance(image, SeedreamProvider)
    assert image.base_url == "https://ark.example/api/v3"
    assert image.model == "seedream-model"


async def test_openai_compatible_llm_request_without_key(
    monkeypatch, tmp_path, isolated_env
):
    env, _ = isolated_env
    _set_env(
        env,
        "LLM_PROVIDER=openai_compatible\n"
        "CUSTOM_LLM_BASE_URL=http://127.0.0.1:11434/v1\n"
        "CUSTOM_LLM_MODEL=local-model\n"
        "CUSTOM_LLM_API_KEY=\n",
    )
    captured: dict = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {"message": {"content": '{"ok": true}'}, "finish_reason": "stop"}
                ],
                "usage": {"prompt_tokens": 3, "completion_tokens": 2},
            }

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, headers=None, json=None):
            captured.update(url=url, headers=headers, json=json)
            return FakeResponse()

    monkeypatch.setattr("app.providers.llm.httpx.AsyncClient", FakeAsyncClient)
    llm = build_llm()
    assert await llm.chat_json("system", "user") == {"ok": True}
    assert captured["url"] == "http://127.0.0.1:11434/v1/chat/completions"
    assert captured["json"]["model"] == "local-model"
    assert "thinking" not in captured["json"]
    assert "response_format" not in captured["json"]
    assert "Authorization" not in captured["headers"]


async def test_openai_compatible_image_provider_b64(
    monkeypatch, tmp_path, isolated_env
):
    env, _ = isolated_env
    _set_env(
        env,
        "IMAGE_PROVIDER=openai_compatible\n"
        "CUSTOM_IMAGE_BASE_URL=http://img.local/v1\n"
        "CUSTOM_IMAGE_MODEL=img-model\n"
        "CUSTOM_IMAGE_API_KEY=\n",
    )
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), "red").save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    captured: dict = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {"data": [{"b64_json": encoded}]}

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, headers=None, json=None):
            captured.update(url=url, headers=headers, json=json)
            return FakeResponse()

    monkeypatch.setattr("app.providers.imagegen.httpx.AsyncClient", FakeAsyncClient)
    provider = build_image_provider()
    out = tmp_path / "out.png"
    await provider.generate("a prism", out, "64x64")
    assert out.is_file()
    assert captured["url"] == "http://img.local/v1/images/generations"
    assert captured["json"] == {
        "model": "img-model",
        "prompt": "a prism",
        "size": "64x64",
    }
    assert "Authorization" not in captured["headers"]


async def test_web_image_search_skips_non_deepseek_provider(tmp_path):
    class NoWebLLM:
        supports_web_search = False

        async def chat_web_search_json(self, *args, **kwargs):
            raise AssertionError("should not call web search")

    result = await search_web_images_for_shot(
        NoWebLLM(),
        context={"title": "t", "topic": "t", "summary": ""},
        payload={"shot_id": "s1"},
        workdir=tmp_path,
        max_images=2,
        timeout_s=10,
    )
    assert result == []
