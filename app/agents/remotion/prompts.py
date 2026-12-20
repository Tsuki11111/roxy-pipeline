"""加载 Remotion 提示词、风格指南、构图模式与 Skill。"""

from __future__ import annotations

import hashlib
from functools import lru_cache
from pathlib import Path
from string import Template

from app.agents.remotion.patterns import PATTERN_MAP, get_pattern

PROMPTS_DIR = Path(__file__).resolve().parents[3] / "prompts" / "remotion"
STYLES_DIR = PROMPTS_DIR / "styles"
PATTERNS_DIR = PROMPTS_DIR / "patterns"
SKILL_PATH = (
    Path(__file__).resolve().parent / "skills" / "remotion_shot" / "SKILL.md"
)
PLAN_PROMPT_FILES = ("plan_system.md", "plan_episode.md")


@lru_cache(maxsize=64)
def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_skill() -> str:
    return _read(SKILL_PATH)


def load_system_prompt() -> str:
    return _read(PROMPTS_DIR / "system.md") + "\n\n" + load_skill()


def load_prompt(name: str, **values: object) -> str:
    return Template(_read(PROMPTS_DIR / name)).substitute(values)


def load_style_guide(style_id: str) -> str:
    path = STYLES_DIR / f"{style_id}.md"
    if not path.is_file():
        raise FileNotFoundError(f"style guide not found: {style_id}")
    return _read(path)


def style_hash(style_id: str) -> str:
    return hashlib.sha256(load_style_guide(style_id).encode("utf-8")).hexdigest()


def load_pattern(pattern_id: str) -> str:
    if get_pattern(pattern_id) is None:
        raise FileNotFoundError(f"pattern not found: {pattern_id}")
    path = PATTERNS_DIR / f"{pattern_id}.md"
    if not path.is_file():
        raise FileNotFoundError(f"pattern doc not found: {pattern_id}")
    return _read(path)


def load_plan_system_prompt() -> str:
    return _read(PROMPTS_DIR / "plan_system.md")


def load_plan_prompt(**values: object) -> str:
    return Template(_read(PROMPTS_DIR / "plan_episode.md")).substitute(values)


def patterns_hash() -> str:
    digest = hashlib.sha256()
    for pattern_id in sorted(PATTERN_MAP):
        digest.update(pattern_id.encode("utf-8"))
        digest.update(load_pattern(pattern_id).encode("utf-8"))
    return digest.hexdigest()


def plan_prompt_hash() -> str:
    digest = hashlib.sha256()
    for name in PLAN_PROMPT_FILES:
        digest.update(name.encode("utf-8"))
        digest.update(_read(PROMPTS_DIR / name).encode("utf-8"))
    for path in sorted(PATTERNS_DIR.glob("*.md")):
        digest.update(b"patterns/" + path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prompt_hash() -> str:
    digest = hashlib.sha256()
    for path in sorted(PROMPTS_DIR.rglob("*.md")):
        digest.update(path.relative_to(PROMPTS_DIR).as_posix().encode("utf-8"))
        digest.update(path.read_bytes())
    digest.update(b"skill/" + SKILL_PATH.name.encode("utf-8"))
    digest.update(SKILL_PATH.read_bytes())
    return digest.hexdigest()
