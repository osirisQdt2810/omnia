"""A feature several samples bring is explained for all of them: its guide's first words name each."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

_DOCS = Path(__file__).resolve().parents[2] / "docs"
#: A member is installed with its course: the course's name is the one a learner looks for.
_GUIDES = ("study-path", "idea-by-idea", "teacher-note")


def _samples() -> dict[str, dict]:
    found = {}
    for path in (_DOCS / "samples").glob("*/sample.md"):
        block = re.search(r"\{\n.*?\n\}(?=\n)", path.read_text("utf-8"), re.S)
        assert block is not None, path
        found[path.parent.name] = json.loads(block[0])
    return found


def _title(sample: dict) -> str:
    title = sample["title"]
    return title if isinstance(title, str) else title["en"]


def _courses(feature: str) -> set[str]:
    """The names of the samples a learner installs to have ``feature``."""
    samples = _samples()
    home = {
        member: name
        for name, sample in samples.items()
        for member in sample.get("members", ())
    }
    using = {name for name, s in samples.items() if feature in s.get("features", {})}
    return {_title(samples[home.get(name, name)]) for name in using}


@pytest.mark.parametrize("guide", _GUIDES)
@pytest.mark.parametrize("page", ["README.md", "README.vi.md"])
def test_every_course_is_named_before_the_first_step(guide, page):
    feature = {"idea-by-idea": "lesson_walk"}.get(guide, guide.replace("-", "_"))
    opening = (_DOCS / "guidance" / guide / page).read_text("utf-8").split("\n1. ")[0]

    assert _courses(feature)
    assert [
        name for name in _courses(feature) if name not in opening.replace("\n", " ")
    ] == []
