"""Every default a guide quotes names its setting, and that setting exists.

A guide that states a threshold the learner can change says it is the default and names the
setting in bold; right after it, a hidden marker names the setting by its component and config
field: ``(21 days by default)<!-- setting: word_mastery.unlock_stability_days -->``. The guide
reader drops the marker today; a later one reads it to show the learner's current value. A
renamed field or component would leave the marker pointing nowhere, silently: checked here
over ``docs/guidance`` and ``docs/samples``.
"""

from __future__ import annotations

import functools
import re
from pathlib import Path

import pytest

from tests.conftest import REPO_ROOT

_ROOTS = (REPO_ROOT / "docs" / "guidance", REPO_ROOT / "docs" / "samples")
#: Any hidden note that says it names a setting, well formed or not.
_ANY_MARKER = re.compile(r"<!--\s*setting\b.*?-->")
_MARKER = re.compile(r"<!-- setting: ([a-z0-9_]+)\.([a-z0-9_]+) -->")


def _pages() -> list[Path]:
    return sorted(page for root in _ROOTS for page in root.rglob("*.md"))


def _markers() -> list[tuple[str, str]]:
    """``(page, marker)`` for every setting marker in the guides."""
    return [
        (str(page.relative_to(REPO_ROOT)), marker)
        for page in _pages()
        for marker in _ANY_MARKER.findall(page.read_text(encoding="utf-8"))
    ]


@functools.cache
def _config_fields() -> dict[str, frozenset[str]]:
    """Each registered component's id, with its config model's field keys."""
    import omnia.plugins  # noqa: F401 - the import is what runs every @register
    from omnia.core.registry import COMPONENT_REGISTRY

    return {
        component_id: frozenset(cls.config_model.__fields__ if cls.config_model else ())
        for component_id, cls in COMPONENT_REGISTRY.items()
    }


class TestTheSettingMarkers:
    def test_the_guides_have_markers(self):
        assert len(_markers()) >= 10

    @pytest.mark.parametrize(("page", "marker"), _markers())
    def test_each_names_an_existing_component_and_field(self, page, marker):
        match = _MARKER.fullmatch(marker)
        assert match, f"{page}: {marker!r} is not <!-- setting: component.field -->"
        component, key = match.groups()
        fields = _config_fields()

        assert component in fields, f"{page}: no component {component!r}"
        assert key in fields[component], f"{page}: {component} has no field {key!r}"

    @pytest.mark.parametrize(
        "page",
        [p for p in _pages() if p.name.endswith(".vi.md")],
        ids=lambda p: str(p.relative_to(REPO_ROOT)),
    )
    def test_a_translation_names_the_same_settings_in_order(self, page):
        english = page.with_name(page.name.replace(".vi.md", ".md"))
        if not english.is_file():
            return

        def named(path: Path) -> list[str]:
            return _ANY_MARKER.findall(path.read_text(encoding="utf-8"))

        assert named(page) == named(english)

    @pytest.mark.parametrize(
        "page", _pages(), ids=lambda p: str(p.relative_to(REPO_ROOT))
    )
    def test_a_marker_follows_the_default_it_names(self, page):
        # "(21 days by default)<!-- … -->", "(mặc định 21 ngày)<!-- … -->": right after it.
        for line in page.read_text(encoding="utf-8").splitlines():
            for match in _ANY_MARKER.finditer(line):
                assert line[: match.start()].endswith(")"), (page.name, line)
