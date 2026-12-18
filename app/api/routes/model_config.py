"""模型配置 API：CC Switch 风格的供应商配置集合。

多套供应商配置保存在本地 data/model_profiles.json（gitignore）；
「启用」某个配置时把它同步写入本地 .env，API 进程与 Celery worker 按 .env mtime 热加载。
"""

from __future__ import annotations

import json
import os
import re
import uuid
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import APIRouter, HTTPException

from app.core import config as config_module
from app.core.config import (
    Settings,
    clear_settings_cache,
    get_settings,
    normalize_provider_id,
)
from app.schemas.core import (
    ImageProbePayload,
    ImageProfilePayload,
    LlmProbePayload,
    LlmProfilePayload,
    ModelConfigRead,
    ModelListResult,
    ProviderProfileRead,
    ProviderTestResult,
)

router = APIRouter(prefix="/api/v1/model-config", tags=["model-config"])

PROFILES_FILE_PATH = config_module.PROJECT_ROOT / "data" / "model_profiles.json"
Side = Literal["llm", "image"]

_LLM_FIELDS: dict[str, tuple[str, str, str]] = {
    "deepseek": ("deepseek_base_url", "deepseek_model", "deepseek_api_key"),
    "ark": ("ark_base_url", "ark_model_strong", "ark_api_key"),
    "openai_compatible": (
        "custom_llm_base_url",
        "custom_llm_model",
        "custom_llm_api_key",
    ),
}
_IMAGE_FIELDS: dict[str, tuple[str | None, str | None, str | None]] = {
    "ark": (None, "ark_image_model", None),
    "openai_compatible": (
        "custom_image_base_url",
        "custom_image_model",
        "custom_image_api_key",
    ),
    "mock": (None, None, None),
}
_DEFAULT_NAMES: dict[tuple[str, str], str] = {
    ("llm", "deepseek"): "DeepSeek 官方",
    ("llm", "ark"): "火山方舟（豆包）",
    ("llm", "openai_compatible"): "自定义文本模型",
    ("image", "ark"): "火山方舟 Seedream",
    ("image", "openai_compatible"): "自定义图像模型",
    ("image", "mock"): "Mock 占位",
}


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def _key_state(value: str) -> tuple[bool, str]:
    raw = (value or "").strip()
    if not raw:
        return False, ""
    if len(raw) <= 6:
        return True, "••••"
    return True, f"••••{raw[-4:]}"


def _effective_kind(side: Side, settings: Settings) -> str:
    valid = _LLM_FIELDS if side == "llm" else _IMAGE_FIELDS
    raw = settings.llm_provider if side == "llm" else settings.image_provider
    kind = normalize_provider_id(raw)
    if kind in valid:
        return kind
    return "deepseek" if side == "llm" else "ark"


def _kind_profile(
    side: Side, kind: str, settings: Settings, profile_id: str
) -> dict[str, Any]:
    base_url, model, api_key = "", "", ""
    if side == "llm":
        url_attr, model_attr, key_attr = _LLM_FIELDS[kind]
        base_url = str(getattr(settings, url_attr) or "")
        model = str(getattr(settings, model_attr) or "")
        api_key = str(getattr(settings, key_attr) or "")
    else:
        url_attr, model_attr, key_attr = _IMAGE_FIELDS[kind]
        base_url = str(getattr(settings, url_attr) or "") if url_attr else ""
        model = str(getattr(settings, model_attr) or "") if model_attr else ""
        api_key = str(getattr(settings, key_attr) or "") if key_attr else ""
        if kind == "ark":
            base_url = ""
            api_key = ""
        elif kind == "mock":
            model = "mock"
    return {
        "id": profile_id,
        "name": _DEFAULT_NAMES[(side, kind)],
        "kind": kind,
        "base_url": base_url,
        "model": model,
        "api_key": api_key,
    }


def _default_store(settings: Settings) -> dict[str, Any]:
    llm_kind = _effective_kind("llm", settings)
    image_kind = _effective_kind("image", settings)
    llm_profiles = [
        _kind_profile("llm", "deepseek", settings, "llm-deepseek"),
        _kind_profile("llm", "ark", settings, "llm-ark"),
    ]
    if (
        settings.custom_llm_base_url
        or settings.custom_llm_model
        or llm_kind == "openai_compatible"
    ):
        llm_profiles.append(
            _kind_profile(
                "llm", "openai_compatible", settings, "llm-openai-compatible"
            )
        )
    image_profiles = [_kind_profile("image", "ark", settings, "image-ark")]
    if (
        settings.custom_image_base_url
        or settings.custom_image_model
        or image_kind == "openai_compatible"
    ):
        image_profiles.append(
            _kind_profile(
                "image", "openai_compatible", settings, "image-openai-compatible"
            )
        )
    if image_kind == "mock":
        image_profiles.append(_kind_profile("image", "mock", settings, "image-mock"))
    return {
        "version": 1,
        "llm": {"active_id": "", "profiles": llm_profiles},
        "image": {"active_id": "", "profiles": image_profiles},
    }


def _load_store(settings: Settings) -> dict[str, Any]:
    path = Path(PROFILES_FILE_PATH)
    store: dict[str, Any] | None = None
    if path.exists():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                store = raw
        except (OSError, json.JSONDecodeError):
            store = None
    if store is None:
        store = {}
    store.setdefault("version", 1)
    defaults: dict[str, Any] | None = None
    for side in ("llm", "image"):
        section = store.get(side)
        if not isinstance(section, dict):
            section = {"active_id": "", "profiles": []}
            store[side] = section
        raw_profiles = section.get("profiles")
        profiles: list[dict[str, Any]] = []
        valid_kinds = _LLM_FIELDS if side == "llm" else _IMAGE_FIELDS
        if isinstance(raw_profiles, list):
            for item in raw_profiles:
                if not isinstance(item, dict):
                    continue
                profile_id = str(item.get("id") or "").strip()
                kind = str(item.get("kind") or "").strip()
                if not profile_id or kind not in valid_kinds:
                    continue
                if any(existing["id"] == profile_id for existing in profiles):
                    continue
                profiles.append(
                    {
                        "id": profile_id,
                        "name": str(item.get("name") or kind),
                        "kind": kind,
                        "base_url": str(item.get("base_url") or ""),
                        "model": str(item.get("model") or ""),
                        "api_key": str(item.get("api_key") or ""),
                    }
                )
        if not profiles:
            if defaults is None:
                defaults = _default_store(settings)
            section = defaults[side]
            store[side] = section
        else:
            section["profiles"] = profiles
            if not isinstance(section.get("active_id"), str):
                section["active_id"] = ""
    return store


def _apply_settings_to_profile(
    side: Side, profile: dict[str, Any], settings: Settings
) -> None:
    kind = profile["kind"]
    if side == "llm":
        url_attr, model_attr, key_attr = _LLM_FIELDS[kind]
        profile["base_url"] = str(getattr(settings, url_attr) or "")
        profile["model"] = str(getattr(settings, model_attr) or "")
        profile["api_key"] = str(getattr(settings, key_attr) or "")
        return
    if kind == "ark":
        profile["base_url"] = settings.ark_base_url
        profile["model"] = settings.ark_image_model
        profile["api_key"] = settings.ark_api_key
    elif kind == "openai_compatible":
        profile["base_url"] = settings.custom_image_base_url
        profile["model"] = settings.custom_image_model
        profile["api_key"] = settings.custom_image_api_key
    else:
        profile["base_url"] = ""
        profile["model"] = "mock"
        profile["api_key"] = ""


def _sync_section(store: dict[str, Any], side: Side, settings: Settings) -> None:
    section = store[side]
    profiles: list[dict[str, Any]] = section["profiles"]
    kind = _effective_kind(side, settings)
    active = next(
        (item for item in profiles if item["id"] == section.get("active_id")), None
    )
    if active is None or active["kind"] != kind:
        active = next((item for item in profiles if item["kind"] == kind), None)
        if active is None:
            preferred = f"{side}-{kind.replace('_', '-')}"
            existing_ids = {item["id"] for item in profiles}
            profile_id = preferred if preferred not in existing_ids else _new_id()
            active = _kind_profile(side, kind, settings, profile_id)
            profiles.append(active)
        section["active_id"] = active["id"]
    _apply_settings_to_profile(side, active, settings)


def _load_state() -> tuple[dict[str, Any], Settings]:
    settings = get_settings()
    store = _load_store(settings)
    _sync_section(store, "llm", settings)
    _sync_section(store, "image", settings)
    return store, settings


def _save_store(store: dict[str, Any]) -> None:
    path = Path(PROFILES_FILE_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(store, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    os.replace(tmp, path)


def _profile_read(
    side: Side,
    profile: dict[str, Any],
    active_id: str,
    settings: Settings,
) -> ProviderProfileRead:
    base_url = profile["base_url"]
    model = profile["model"]
    api_key = profile["api_key"]
    if side == "image":
        if profile["kind"] == "ark":
            base_url = settings.ark_base_url
            api_key = settings.ark_api_key
        elif profile["kind"] == "mock":
            base_url = ""
            model = "mock"
            api_key = ""
    key_set, key_hint = _key_state(api_key)
    return ProviderProfileRead(
        id=profile["id"],
        name=profile["name"],
        kind=profile["kind"],
        base_url=base_url,
        model=model,
        api_key_set=key_set,
        api_key_hint=key_hint,
        active=profile["id"] == active_id,
    )


def _build_config(store: dict[str, Any], settings: Settings) -> ModelConfigRead:
    llm_provider = normalize_provider_id(settings.llm_provider)
    image_provider = normalize_provider_id(settings.image_provider)
    return ModelConfigRead(
        llm_provider=llm_provider,
        image_provider=image_provider,
        tts_provider=normalize_provider_id(settings.tts_provider),
        web_search_available=llm_provider == "deepseek",
        llm_profiles=[
            _profile_read("llm", item, store["llm"]["active_id"], settings)
            for item in store["llm"]["profiles"]
        ],
        image_profiles=[
            _profile_read("image", item, store["image"]["active_id"], settings)
            for item in store["image"]["profiles"]
        ],
    )


def _clean(value: str | None, label: str) -> str:
    cleaned = (value or "").strip()
    if "\n" in cleaned or "\r" in cleaned:
        raise HTTPException(status_code=422, detail=f"{label} 不能包含换行符")
    return cleaned


def _require_url(value: str, label: str) -> None:
    if not value:
        raise HTTPException(status_code=422, detail=f"{label} 不能为空")
    if not value.startswith(("http://", "https://")):
        raise HTTPException(
            status_code=422, detail=f"{label} 必须以 http:// 或 https:// 开头"
        )


def _validate_name(name: str) -> str:
    cleaned = _clean(name, "供应商名称")
    if not cleaned:
        raise HTTPException(status_code=422, detail="供应商名称不能为空")
    return cleaned


def _validate_profile_fields(
    side: Side, kind: str, base_url: str, model: str
) -> None:
    if side == "llm":
        _require_url(base_url, "Base URL")
        if not model:
            raise HTTPException(status_code=422, detail="模型名不能为空")
    elif kind == "ark":
        if not model:
            raise HTTPException(status_code=422, detail="图像模型名不能为空")
    elif kind == "openai_compatible":
        _require_url(base_url, "Base URL")
        if not model:
            raise HTTPException(status_code=422, detail="图像模型名不能为空")


def _find_profile(
    store: dict[str, Any], side: Side, profile_id: str
) -> dict[str, Any]:
    profile = next(
        (
            item
            for item in store[side]["profiles"]
            if item["id"] == profile_id
        ),
        None,
    )
    if profile is None:
        raise HTTPException(status_code=404, detail="供应商配置不存在")
    return profile


def _env_value(value: str) -> str:
    if value == "" or re.fullmatch(r"[^\s#\"']+", value):
        return value
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _update_env_file(path: Path, updates: dict[str, str]) -> None:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    seen: set[str] = set()
    output: list[str] = []
    for line in lines:
        match = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
        if match and match.group(1) in updates:
            key = match.group(1)
            if key not in seen:
                output.append(f"{key}={_env_value(updates[key])}")
                seen.add(key)
        else:
            output.append(line)
    for key, value in updates.items():
        if key not in seen:
            output.append(f"{key}={_env_value(value)}")
    text = "\n".join(output).rstrip("\n") + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _env_updates_for_profile(side: Side, profile: dict[str, Any]) -> dict[str, str]:
    kind = profile["kind"]
    if side == "llm":
        updates = {"LLM_PROVIDER": kind}
        if kind == "deepseek":
            updates.update(
                {
                    "DEEPSEEK_BASE_URL": profile["base_url"],
                    "DEEPSEEK_MODEL": profile["model"],
                    "DEEPSEEK_API_KEY": profile.get("api_key", ""),
                }
            )
        elif kind == "ark":
            updates.update(
                {
                    "ARK_BASE_URL": profile["base_url"],
                    "ARK_MODEL_STRONG": profile["model"],
                    "ARK_API_KEY": profile.get("api_key", ""),
                }
            )
        else:
            updates.update(
                {
                    "CUSTOM_LLM_BASE_URL": profile["base_url"],
                    "CUSTOM_LLM_MODEL": profile["model"],
                    "CUSTOM_LLM_API_KEY": profile.get("api_key", ""),
                }
            )
        return updates
    updates = {"IMAGE_PROVIDER": kind}
    if kind == "ark":
        updates["ARK_IMAGE_MODEL"] = profile["model"]
    elif kind == "openai_compatible":
        updates.update(
            {
                "CUSTOM_IMAGE_BASE_URL": profile["base_url"],
                "CUSTOM_IMAGE_MODEL": profile["model"],
                "CUSTOM_IMAGE_API_KEY": profile.get("api_key", ""),
            }
        )
    return updates


def _write_env(updates: dict[str, str]) -> Settings:
    _update_env_file(Path(config_module.ENV_FILE_PATH), updates)
    clear_settings_cache()
    return get_settings()


def _create_profile(
    side: Side, payload: LlmProfilePayload | ImageProfilePayload
) -> ModelConfigRead:
    store, settings = _load_state()
    kind = payload.kind
    name = _validate_name(payload.name)
    base_url = _clean(payload.base_url, "Base URL")
    model = _clean(payload.model, "模型名")
    api_key = _clean(payload.api_key, "API Key") if payload.api_key else ""
    _validate_profile_fields(side, kind, base_url, model)
    if side == "image" and kind == "mock":
        base_url, model, api_key = "", "mock", ""
    elif side == "image" and kind == "ark":
        base_url, api_key = "", ""
    store[side]["profiles"].append(
        {
            "id": _new_id(),
            "name": name,
            "kind": kind,
            "base_url": base_url,
            "model": model,
            "api_key": api_key,
        }
    )
    _save_store(store)
    return _build_config(store, settings)


def _update_profile(
    side: Side,
    profile_id: str,
    payload: LlmProfilePayload | ImageProfilePayload,
) -> ModelConfigRead:
    store, settings = _load_state()
    profile = _find_profile(store, side, profile_id)
    kind = payload.kind
    name = _validate_name(payload.name)
    base_url = _clean(payload.base_url, "Base URL")
    model = _clean(payload.model, "模型名")
    _validate_profile_fields(side, kind, base_url, model)
    old_key = profile.get("api_key", "")
    if payload.api_key is not None and payload.api_key.strip():
        api_key = _clean(payload.api_key, "API Key")
    else:
        api_key = old_key if kind == profile.get("kind") else ""
    if side == "image" and kind == "mock":
        base_url, model, api_key = "", "mock", ""
    elif side == "image" and kind == "ark":
        base_url, api_key = "", ""
    profile.update(
        {
            "name": name,
            "kind": kind,
            "base_url": base_url,
            "model": model,
            "api_key": api_key,
        }
    )
    if profile["id"] == store[side]["active_id"]:
        settings = _write_env(_env_updates_for_profile(side, profile))
        _apply_settings_to_profile(side, profile, settings)
        other: Side = "image" if side == "llm" else "llm"
        _sync_section(store, other, settings)
    _save_store(store)
    return _build_config(store, settings)


def _delete_profile(side: Side, profile_id: str) -> ModelConfigRead:
    store, settings = _load_state()
    profile = _find_profile(store, side, profile_id)
    if profile["id"] == store[side]["active_id"]:
        raise HTTPException(
            status_code=409,
            detail="当前使用中的配置不能删除，请先启用其他供应商",
        )
    store[side]["profiles"] = [
        item for item in store[side]["profiles"] if item["id"] != profile_id
    ]
    _save_store(store)
    return _build_config(store, settings)


def _activate_profile(side: Side, profile_id: str) -> ModelConfigRead:
    store, settings = _load_state()
    profile = _find_profile(store, side, profile_id)
    _validate_profile_fields(
        side, profile["kind"], profile["base_url"], profile["model"]
    )
    settings = _write_env(_env_updates_for_profile(side, profile))
    store[side]["active_id"] = profile["id"]
    _apply_settings_to_profile(side, profile, settings)
    other: Side = "image" if side == "llm" else "llm"
    _sync_section(store, other, settings)
    _save_store(store)
    return _build_config(store, settings)


def _duplicate_profile(side: Side, profile_id: str) -> ModelConfigRead:
    store, settings = _load_state()
    profile = _find_profile(store, side, profile_id)
    copy = dict(profile)
    copy["id"] = _new_id()
    copy["name"] = f"{profile['name']} 副本"[:100]
    store[side]["profiles"].append(copy)
    _save_store(store)
    return _build_config(store, settings)


def _resolve_probe(
    side: Side, payload: LlmProbePayload | ImageProbePayload
) -> tuple[str, str, str, str]:
    store, settings = _load_state()
    kind = payload.kind
    base_url = _clean(payload.base_url, "Base URL")
    model = _clean(payload.model, "模型名")
    api_key = (
        _clean(payload.api_key, "API Key")
        if payload.api_key and payload.api_key.strip()
        else ""
    )
    if side == "image":
        if kind == "ark":
            _require_url(settings.ark_base_url, "火山方舟 Base URL")
            return kind, settings.ark_base_url.rstrip("/"), model, settings.ark_api_key
        if kind == "mock":
            return kind, "", "mock", ""
    stored_key = ""
    if payload.profile_id:
        profile = next(
            (
                item
                for item in store[side]["profiles"]
                if item["id"] == payload.profile_id
            ),
            None,
        )
        if profile is None:
            raise HTTPException(status_code=404, detail="供应商配置不存在")
        if profile["kind"] == kind:
            stored_key = profile.get("api_key", "")
            if not base_url:
                base_url = profile.get("base_url", "")
            if not model:
                model = profile.get("model", "")
    api_key = api_key or stored_key
    _require_url(base_url, "Base URL")
    return kind, base_url.rstrip("/"), model, api_key


def _key_required(side: Side, kind: str) -> bool:
    if side == "llm":
        return kind in {"deepseek", "ark"}
    return kind == "ark"


def _probe_headers(api_key: str) -> dict[str, str]:
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _provider_error_message(response: httpx.Response) -> str:
    detail = ""
    try:
        body = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            detail = str(error.get("message") or error.get("code") or "")
        elif isinstance(error, str):
            detail = error
        if not detail:
            detail = str(body.get("message") or body.get("detail") or "")
    if not detail:
        detail = response.text.strip()[:200]
    return detail[:300]


def _extract_models(payload: Any) -> list[str]:
    if isinstance(payload, dict):
        items = payload.get("data")
        if not isinstance(items, list):
            items = payload.get("models")
    elif isinstance(payload, list):
        items = payload
    else:
        items = []
    models: list[str] = []
    seen: set[str] = set()
    for item in items or []:
        model_id: object = None
        if isinstance(item, str):
            model_id = item
        elif isinstance(item, dict):
            model_id = item.get("id") or item.get("name") or item.get("model")
        if isinstance(model_id, str):
            cleaned = model_id.strip()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                models.append(cleaned)
    return sorted(models, key=str.lower)


async def _request_models(
    base_url: str, api_key: str
) -> tuple[int | None, list[str], str]:
    url = f"{base_url.rstrip('/')}/models"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=_probe_headers(api_key))
    except httpx.TimeoutException:
        return None, [], "请求超时，请检查 Base URL 或网络连接"
    except httpx.HTTPError as exc:
        return None, [], f"网络请求失败：{str(exc)[:200]}"
    if response.status_code == 200:
        try:
            payload = response.json()
        except ValueError:
            return None, [], "模型列表响应不是合法 JSON"
        return 200, _extract_models(payload), ""
    if response.status_code in {401, 403}:
        return (
            response.status_code,
            [],
            f"API Key 认证失败（HTTP {response.status_code}）："
            f"{_provider_error_message(response)}",
        )
    return (
        response.status_code,
        [],
        f"HTTP {response.status_code}：{_provider_error_message(response)}",
    )


async def _ping_chat_completion(
    kind: str, base_url: str, model: str, api_key: str
) -> tuple[bool, str]:
    body: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": "ping"}],
        "max_tokens": 1,
        "temperature": 0,
        "stream": False,
    }
    if kind == "deepseek":
        body["thinking"] = {"type": "disabled"}
    url = f"{base_url.rstrip('/')}/chat/completions"
    headers = _probe_headers(api_key)
    headers["Content-Type"] = "application/json"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=body)
    except httpx.TimeoutException:
        return False, "请求超时，请检查 Base URL 或网络连接"
    except httpx.HTTPError as exc:
        return False, f"网络请求失败：{str(exc)[:200]}"
    if response.status_code == 200:
        return True, f"连接成功：模型「{model}」响应正常"
    if response.status_code in {401, 403}:
        return (
            False,
            f"API Key 认证失败（HTTP {response.status_code}）："
            f"{_provider_error_message(response)}",
        )
    return False, f"HTTP {response.status_code}：{_provider_error_message(response)}"


async def _test_provider(
    side: Side, payload: LlmProbePayload | ImageProbePayload
) -> ProviderTestResult:
    kind, base_url, model, api_key = _resolve_probe(side, payload)
    if side == "image" and kind == "mock":
        return ProviderTestResult(ok=True, message="Mock 占位不调用外部服务，无需测试")
    if _key_required(side, kind) and not api_key:
        return ProviderTestResult(ok=False, message="未配置 API Key")
    status, models, error = await _request_models(base_url, api_key)
    if status == 200:
        count_text = f"获取到 {len(models)} 个模型" if models else "模型列表为空"
        key_text = "API Key 有效，" if api_key else ""
        return ProviderTestResult(
            ok=True, message=f"连接成功：{key_text}{count_text}"
        )
    if side == "llm" and status in {404, 405}:
        if model:
            ok, message = await _ping_chat_completion(kind, base_url, model, api_key)
            return ProviderTestResult(ok=ok, message=message)
        return ProviderTestResult(
            ok=False,
            message="该服务不支持 /models 接口，请填写模型名后重新测试",
        )
    return ProviderTestResult(ok=False, message=error or "连接失败")


async def _list_models(
    side: Side, payload: LlmProbePayload | ImageProbePayload
) -> ModelListResult:
    kind, base_url, _model, api_key = _resolve_probe(side, payload)
    if side == "image" and kind == "mock":
        raise HTTPException(status_code=422, detail="Mock 占位不需要获取模型列表")
    if _key_required(side, kind) and not api_key:
        raise HTTPException(status_code=422, detail="未配置 API Key")
    status, models, error = await _request_models(base_url, api_key)
    if status != 200:
        raise HTTPException(status_code=400, detail=error or "获取模型列表失败")
    return ModelListResult(models=models)


@router.get("", response_model=ModelConfigRead)
async def get_model_config() -> ModelConfigRead:
    store, settings = _load_state()
    return _build_config(store, settings)


@router.post("/llm/test", response_model=ProviderTestResult)
async def test_llm_profile(payload: LlmProbePayload) -> ProviderTestResult:
    return await _test_provider("llm", payload)


@router.post("/llm/models", response_model=ModelListResult)
async def list_llm_models(payload: LlmProbePayload) -> ModelListResult:
    return await _list_models("llm", payload)


@router.post("/image/test", response_model=ProviderTestResult)
async def test_image_profile(payload: ImageProbePayload) -> ProviderTestResult:
    return await _test_provider("image", payload)


@router.post("/image/models", response_model=ModelListResult)
async def list_image_models(payload: ImageProbePayload) -> ModelListResult:
    return await _list_models("image", payload)


@router.post("/llm/profiles", response_model=ModelConfigRead)
async def create_llm_profile(payload: LlmProfilePayload) -> ModelConfigRead:
    return _create_profile("llm", payload)


@router.put("/llm/profiles/{profile_id}", response_model=ModelConfigRead)
async def update_llm_profile(
    profile_id: str, payload: LlmProfilePayload
) -> ModelConfigRead:
    return _update_profile("llm", profile_id, payload)


@router.delete("/llm/profiles/{profile_id}", response_model=ModelConfigRead)
async def delete_llm_profile(profile_id: str) -> ModelConfigRead:
    return _delete_profile("llm", profile_id)


@router.post("/llm/profiles/{profile_id}/activate", response_model=ModelConfigRead)
async def activate_llm_profile(profile_id: str) -> ModelConfigRead:
    return _activate_profile("llm", profile_id)


@router.post("/llm/profiles/{profile_id}/duplicate", response_model=ModelConfigRead)
async def duplicate_llm_profile(profile_id: str) -> ModelConfigRead:
    return _duplicate_profile("llm", profile_id)


@router.post("/image/profiles", response_model=ModelConfigRead)
async def create_image_profile(payload: ImageProfilePayload) -> ModelConfigRead:
    return _create_profile("image", payload)


@router.put("/image/profiles/{profile_id}", response_model=ModelConfigRead)
async def update_image_profile(
    profile_id: str, payload: ImageProfilePayload
) -> ModelConfigRead:
    return _update_profile("image", profile_id, payload)


@router.delete("/image/profiles/{profile_id}", response_model=ModelConfigRead)
async def delete_image_profile(profile_id: str) -> ModelConfigRead:
    return _delete_profile("image", profile_id)


@router.post("/image/profiles/{profile_id}/activate", response_model=ModelConfigRead)
async def activate_image_profile(profile_id: str) -> ModelConfigRead:
    return _activate_profile("image", profile_id)


@router.post("/image/profiles/{profile_id}/duplicate", response_model=ModelConfigRead)
async def duplicate_image_profile(profile_id: str) -> ModelConfigRead:
    return _duplicate_profile("image", profile_id)
