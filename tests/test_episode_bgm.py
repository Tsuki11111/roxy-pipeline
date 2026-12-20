from __future__ import annotations

import base64
import io
import math
import re
import struct
import subprocess
import wave
from pathlib import Path

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.models.core import (
    Episode,
    EpisodeStatus,
    OutboxEvent,
    ScriptLine,
    Shot,
)
from app.render.encode import concat_and_mux, get_ffmpeg
from app.render.models import BgmSpec, EpisodeSpec
from app.render.service import spec_hash


def _wav_bytes(duration_ms: int = 2000, freq: int = 440, rate: int = 8000) -> bytes:
    buf = io.BytesIO()
    frames = int(rate * duration_ms / 1000)
    with wave.open(buf, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(rate)
        data = b"".join(
            struct.pack("<h", int(12000 * math.sin(2 * math.pi * freq * i / rate)))
            for i in range(frames)
        )
        writer.writeframes(data)
    return buf.getvalue()


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


async def _seed_shots(session, episode_id: str, shot_ms: int = 2000) -> None:
    for index in (1, 2):
        line = ScriptLine(
            episode_id=episode_id,
            seq=index,
            speaker="roxy",
            section="问题",
            text=f"第{index}句用于背景音乐测试的台词",
            char_count=13,
        )
        session.add(line)
        await session.flush()
        session.add(
            Shot(
                episode_id=episode_id,
                script_line_id=line.id,
                seq=index,
                duration_ms=shot_ms,
                card_type="pure_text",
                card_payload={"text": line.text},
                character_image=None,
                character_position="none",
                bg="paper",
            )
        )
    episode = await session.get(Episode, episode_id)
    episode.status = EpisodeStatus.READY
    await session.commit()


async def test_bgm_upload_trim_audio_and_delete(
    client, episode, session, tmp_path, monkeypatch
):
    _, ep = episode
    monkeypatch.setattr(get_settings(), "asset_root", str(tmp_path / "assets"))
    await _seed_shots(session, ep["id"])

    wav = _wav_bytes(2000)
    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/bgm",
        json={"filename": "theme.wav", "data_base64": _b64(wav)},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["filename"] == "theme.wav"
    assert abs(body["duration_ms"] - 2000) <= 5
    assert body["timeline_start_ms"] == 0
    assert body["source_in_ms"] == 0
    assert abs(body["source_out_ms"] - 2000) <= 5
    assert body["volume"] == 0.3
    first_path = Path(body["path"])
    assert first_path.is_file()

    episode_resp = await client.get(f"/api/v1/episodes/{ep['id']}")
    assert episode_resp.status_code == 200
    assert episode_resp.json()["bgm"]["filename"] == "theme.wav"

    audio_resp = await client.get(f"/api/v1/episodes/{ep['id']}/bgm/audio")
    assert audio_resp.status_code == 200
    assert audio_resp.headers["content-type"].startswith("audio/wav")
    assert audio_resp.content == wav

    trim = {
        "timeline_start_ms": 1000,
        "source_in_ms": 400,
        "source_out_ms": 1800,
        "volume": 0.5,
    }
    response = await client.put(f"/api/v1/episodes/{ep['id']}/bgm", json=trim)
    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["timeline_start_ms"] == 1000
    assert updated["source_in_ms"] == 400
    assert updated["source_out_ms"] == 1800
    assert updated["volume"] == 0.5

    # 超出音频范围、区间过短、超出视频时长、音量越界
    for bad in (
        {**trim, "source_in_ms": 0, "source_out_ms": 3000},
        {**trim, "source_in_ms": 1900, "source_out_ms": 2000},
        {**trim, "timeline_start_ms": 3000, "source_in_ms": 0, "source_out_ms": 1500},
        {**trim, "volume": 1.5},
        {**trim, "source_in_ms": -1},
    ):
        bad_resp = await client.put(f"/api/v1/episodes/{ep['id']}/bgm", json=bad)
        assert bad_resp.status_code == 422, bad

    # 更换背景音乐会清理旧文件
    second = _wav_bytes(1500, freq=660)
    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/bgm",
        json={"filename": "second.wav", "data_base64": _b64(second)},
    )
    assert response.status_code == 201, response.text
    second_body = response.json()
    assert second_body["source_out_ms"] == 1500
    assert not first_path.exists()
    assert Path(second_body["path"]).is_file()

    response = await client.delete(f"/api/v1/episodes/{ep['id']}/bgm")
    assert response.status_code == 204
    assert not Path(second_body["path"]).exists()
    episode_resp = await client.get(f"/api/v1/episodes/{ep['id']}")
    assert episode_resp.json()["bgm"] is None
    assert (
        await client.get(f"/api/v1/episodes/{ep['id']}/bgm/audio")
    ).status_code == 404


async def test_bgm_rejects_bad_files_and_busy_episode(
    client, episode, session, tmp_path, monkeypatch
):
    _, ep = episode
    monkeypatch.setattr(get_settings(), "asset_root", str(tmp_path / "assets"))
    await _seed_shots(session, ep["id"])

    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/bgm",
        json={"filename": "note.txt", "data_base64": _b64(b"hello")},
    )
    assert response.status_code == 422
    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/bgm",
        json={"filename": "broken.mp3", "data_base64": _b64(b"not audio")},
    )
    assert response.status_code == 422
    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/bgm",
        json={"filename": "too-short.wav", "data_base64": _b64(_wav_bytes(100))},
    )
    assert response.status_code == 422

    row = await session.get(Episode, ep["id"])
    row.status = EpisodeStatus.RENDERING
    row.current_node = "render.episode"
    await session.commit()
    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/bgm",
        json={"filename": "theme.wav", "data_base64": _b64(_wav_bytes(1000))},
    )
    assert response.status_code == 409
    response = await client.put(
        f"/api/v1/episodes/{ep['id']}/bgm",
        json={
            "timeline_start_ms": 0,
            "source_in_ms": 0,
            "source_out_ms": 1000,
            "volume": 0.3,
        },
    )
    assert response.status_code == 409


async def test_bgm_enters_render_spec_and_changes_hash(
    client, episode, session, tmp_path, monkeypatch
):
    _, ep = episode
    monkeypatch.setattr(get_settings(), "asset_root", str(tmp_path / "assets"))
    await _seed_shots(session, ep["id"])

    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/actions/build-render-spec"
    )
    assert response.status_code == 200, response.text
    row = await session.get(Episode, ep["id"])
    before_hash = spec_hash(EpisodeSpec.model_validate(row.render_spec))
    assert row.render_spec.get("bgm") is None

    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/bgm",
        json={"filename": "theme.wav", "data_base64": _b64(_wav_bytes(2000))},
    )
    assert response.status_code == 201, response.text
    response = await client.put(
        f"/api/v1/episodes/{ep['id']}/bgm",
        json={
            "timeline_start_ms": 500,
            "source_in_ms": 200,
            "source_out_ms": 1700,
            "volume": 0.25,
        },
    )
    assert response.status_code == 200, response.text

    response = await client.post(f"/api/v1/episodes/{ep['id']}/actions/rerender")
    assert response.status_code == 202, response.text
    await session.refresh(row)
    spec_bgm = row.render_spec["bgm"]
    assert spec_bgm["timeline_start_ms"] == 500
    assert spec_bgm["source_in_ms"] == 200
    assert spec_bgm["source_out_ms"] == 1700
    assert spec_bgm["volume"] == 0.25
    after_hash = spec_hash(EpisodeSpec.model_validate(row.render_spec))
    assert after_hash != before_hash

    event = await session.scalar(
        select(OutboxEvent).where(OutboxEvent.event_type == "render.episode")
    )
    assert event is not None
    assert event.payload["spec"]["bgm"]["source_in_ms"] == 200


def _make_segment(path: Path, seconds: float = 1.0) -> None:
    result = subprocess.run(
        [
            get_ffmpeg(),
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"color=c=blue:s=64x64:r=25:d={seconds}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def _probe_output(path: Path) -> str:
    result = subprocess.run(
        [get_ffmpeg(), "-hide_banner", "-i", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return result.stderr


def test_concat_and_mux_mixes_trimmed_bgm_with_voice(tmp_path):
    segment = tmp_path / "shot.mp4"
    _make_segment(segment, 1.0)
    voice = tmp_path / "voice.wav"
    voice.write_bytes(_wav_bytes(1200))
    bgm_file = tmp_path / "bgm.wav"
    bgm_file.write_bytes(_wav_bytes(2000, freq=220))
    out = tmp_path / "out.mp4"
    bgm = BgmSpec(
        path=str(bgm_file),
        timeline_start_ms=250,
        source_in_ms=500,
        source_out_ms=1200,
        volume=0.4,
    )
    concat_and_mux(
        get_ffmpeg(), [segment], out, 1000, audio_path=voice, bgm=bgm
    )
    info = _probe_output(out)
    assert "Audio: aac" in info
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", info)
    assert match is not None
    seconds = int(match.group(1)) * 3600 + int(match.group(2)) * 60 + float(match.group(3))
    assert abs(seconds - 1.0) < 0.15


def test_concat_and_mux_bgm_without_voice_and_missing_file(tmp_path):
    segment = tmp_path / "shot.mp4"
    _make_segment(segment, 1.0)
    bgm_file = tmp_path / "bgm.wav"
    bgm_file.write_bytes(_wav_bytes(2000, freq=330))
    bgm = BgmSpec(
        path=str(bgm_file),
        timeline_start_ms=0,
        source_in_ms=0,
        source_out_ms=2000,
        volume=0.3,
    )
    out = tmp_path / "out.mp4"
    concat_and_mux(get_ffmpeg(), [segment], out, 1000, audio_path=None, bgm=bgm)
    assert out.is_file() and out.stat().st_size > 0
    assert "Audio: aac" in _probe_output(out)

    missing = BgmSpec(
        path=str(tmp_path / "missing.wav"),
        timeline_start_ms=0,
        source_in_ms=0,
        source_out_ms=500,
        volume=0.3,
    )
    with pytest.raises(FileNotFoundError):
        concat_and_mux(
            get_ffmpeg(), [segment], tmp_path / "out2.mp4", 1000, bgm=missing
        )


def test_bgm_spec_validates_window():
    with pytest.raises(ValueError):
        BgmSpec(
            path="x.wav",
            timeline_start_ms=0,
            source_in_ms=500,
            source_out_ms=500,
        )


async def test_bgm_transcodes_non_browser_format(
    client, episode, session, tmp_path, monkeypatch
):
    _, ep = episode
    monkeypatch.setattr(get_settings(), "asset_root", str(tmp_path / "assets"))
    await _seed_shots(session, ep["id"])

    source = tmp_path / "tone.aac"
    wav = tmp_path / "tone.wav"
    wav.write_bytes(_wav_bytes(1500))
    result = subprocess.run(
        [
            get_ffmpeg(),
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(wav),
            "-c:a",
            "aac",
            "-f",
            "adts",
            str(source),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr

    response = await client.post(
        f"/api/v1/episodes/{ep['id']}/bgm",
        json={"filename": "tone.aac", "data_base64": _b64(source.read_bytes())},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["filename"] == "tone.aac"
    assert body["path"].endswith(".m4a")
    assert body["mime"] == "audio/mp4"
    assert abs(body["duration_ms"] - 1500) <= 250

    audio = await client.get(f"/api/v1/episodes/{ep['id']}/bgm/audio")
    assert audio.status_code == 200
    assert audio.headers["content-type"].startswith("audio/mp4")
