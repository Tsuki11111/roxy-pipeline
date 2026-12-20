from __future__ import annotations

from app.models.core import Episode, ScriptLine, Series, Shot, ShotLine
from app.render.timeline import build_timeline
from app.agents.script.validation import DEFAULT_SECTION_LABELS
from app.agents.storyboard.grammar import load_character_assets
from app.agents.storyboard.spec_builder import build_episode_spec, shot_cache_key

LABELS = ["问题", "解决", "结尾"]
CHARACTER = "character_packs/placeholder/character.png"


def make_rows():
    episode = Episode(id="ep-spec", series_id="ser-spec", title="测试一期")
    series = Series(id="ser-spec", name="测试系列", section_labels=LABELS)
    lines: list[ScriptLine] = []
    shots: list[Shot] = []
    seq = 1
    for label in LABELS:
        for index in range(2):
            line = ScriptLine(
                id=f"line-{seq}",
                episode_id=episode.id,
                seq=seq,
                speaker="narrator",
                section=label,
                text="这是一句测试台词内容",
                char_count=10,
            )
            lines.append(line)
            shots.append(
                Shot(
                    id=f"shot-{seq}",
                    episode_id=episode.id,
                    script_line_id=line.id,
                    seq=seq,
                    duration_ms=2000,
                    card_type="pure_text" if index == 1 else "chat_bubble",
                    card_payload={
                        "style": "conclusion" if index == 1 else "ai_reply",
                        "text": line.text,
                        "motion": "idle_breathe",
                    },
                    character_image=CHARACTER if index == 0 else None,
                    character_position="left" if index == 0 else "none",
                    bg="paper",
                    transition="cut",
                    template_version="v1",
                )
            )
            seq += 1
    return episode, series, lines, shots


def test_build_episode_spec_from_shots():
    episode, series, lines, shots = make_rows()
    spec = build_episode_spec(episode, series, lines, shots)
    assert len(spec.shots) == 6
    assert spec.shots[0].card.text == lines[0].text
    assert spec.shots[0].narration == lines[0].text
    assert spec.shots[0].character is not None
    assert spec.shots[1].character is None
    timeline = build_timeline(spec)
    assert timeline.total_ms == 12000
    assert timeline.shots[0].section_index == 0

    custom = build_episode_spec(
        episode,
        series,
        lines,
        shots,
        background="data/assets/background/custom.png",
        floor="data/assets/background/floor.png",
    )
    assert custom.background == "data/assets/background/custom.png"
    assert custom.floor == "data/assets/background/floor.png"


def test_bust_and_move_are_projected():
    episode, series, lines, shots = make_rows()
    shots[0].character_image = "character_packs/roxy/roxy_bust_calm_01.png"
    shots[0].card_payload = {**shots[0].card_payload, "move": "slide_in_left"}
    spec = build_episode_spec(episode, series, lines, shots)
    character = spec.shots[0].character
    assert character is not None
    assert character.anchor_y == 0
    assert character.move == "slide_in_left"


def test_grouped_shot_builds_lines_and_subtitles():
    episode = Episode(id="ep-group", series_id="ser-group", title="分组测试")
    series = Series(id="ser-group", name="测试系列", section_labels=["问题"])
    lines = [
        ScriptLine(
            id=f"line-{seq}",
            episode_id=episode.id,
            seq=seq,
            speaker="roxy",
            section="问题",
            text=text,
            char_count=len(text),
        )
        for seq, text in enumerate(["牛在草原上", "牛开始奔跑"], start=1)
    ]
    shot = Shot(
        id="shot-1",
        episode_id=episode.id,
        script_line_id=lines[0].id,
        seq=1,
        duration_ms=4000,
        card_type="pure_text",
        card_payload={"text": "牛在草原上 牛开始奔跑"},
        character_position="none",
        bg="paper",
        transition="cut",
        template_version="v1",
        continuity_group="cow-1",
        scene_meta={
            "setting": "草原",
            "entities": [{"id": "cow", "name": "牛", "appearance": "棕色"}],
        },
    )
    shot_lines = {
        shot.id: [
            ShotLine(
                id="sl-1",
                episode_id=episode.id,
                shot_id=shot.id,
                script_line_id=lines[0].id,
                seq=1,
            ),
            ShotLine(
                id="sl-2",
                episode_id=episode.id,
                shot_id=shot.id,
                script_line_id=lines[1].id,
                seq=2,
            ),
        ]
    }
    spec = build_episode_spec(
        episode, series, lines, [shot], shot_lines_by_shot=shot_lines
    )
    assert spec.shots[0].narration == "牛在草原上 牛开始奔跑"
    assert spec.shots[0].line_ids == [line.id for line in lines]
    assert len(spec.shots[0].lines) == 2
    assert spec.shots[0].continuity_group == "cow-1"
    timeline = build_timeline(spec)
    assert len(timeline.shots[0].chunks) == 2
    assert timeline.shots[0].chunks[0].text == "牛在草原上"
    assert timeline.shots[0].chunks[1].text == "牛开始奔跑"


def test_character_catalog_includes_bust_assets():
    assets = load_character_assets("roxy")
    assert any("_bust_" in asset["path"] for asset in assets)


def test_shot_cache_key_is_stable_and_sensitive():
    kwargs = dict(
        text="测试台词",
        card_type="chat_bubble",
        card_payload={"style": "ai_reply"},
        character_image=CHARACTER,
        template_version="v1",
    )
    first = shot_cache_key(**kwargs)
    assert first == shot_cache_key(**kwargs)
    assert first != shot_cache_key(**{**kwargs, "template_version": "v2"})


def test_build_episode_spec_without_series_uses_defaults():
    episode, _, lines, shots = make_rows()
    spec = build_episode_spec(episode, None, lines, shots)
    assert spec.section_labels == DEFAULT_SECTION_LABELS
    assert spec.watermark == ""
