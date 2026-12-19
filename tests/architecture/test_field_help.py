"""Every setting's ⓘ reads in short titled sections, in English and Vietnamese (TODO 38).

A setting's explanation is :class:`~omnia.core.language.i18n.Help`'s shape: **What it is** ·
**What it's for** · **Formula** (only when there is one) · **Example** · **Details** · **Watch
out**, each a few bullets; the shared ⓘ (``gui/shell/kit/web/info-marker.js``) draws it. This
walks every persisted model's form, as the deck-settings check does, the entries of per-note-type
maps included, and fails on a description (or a group's ⓘ) shown in the interface that is not
sectioned, or whose Vietnamese has other sections or another number of bullets.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

from omnia.core.language.i18n import Help, Text
from omnia.gui.shell.kit.assets import read_asset
from tests.architecture.test_group_titles import _forms

#: The two sections every explanation opens with.
_OPENING = ("What it is", "What it's for")


def _explanations() -> Iterator[tuple[str, Text]]:
    """Every interface-language explanation a form shows: ``(where, text)``."""
    seen: set[int] = set()
    for name, fields in _forms():
        for field in fields:
            for where, text in (
                (f"{name}.{field.key}", field.help),
                (f"{name}.{field.key} (group ⓘ)", field.section_info),
            ):
                if isinstance(text, Text) and text.vi and id(text) not in seen:
                    seen.add(id(text))
                    yield where, text


def _problem(text: Text) -> str:
    """What is wrong with ``text``'s shape (``""``: nothing)."""
    en, vi = Help.sections(text), Help.sections(text.vi)
    if en is None or vi is None:
        return "not sectioned (" + ("English" if en is None else "Vietnamese") + ")"
    titles = tuple(title.replace("’", "'") for title, _bullets in en)
    if titles[:2] != _OPENING:
        return f"opens with {titles[:2]}, not {_OPENING}"
    standard = {str(title): title.vi for _key, title in Help.TITLES}
    if [standard.get(title) for title in titles] != [title for title, _b in vi]:
        return "the Vietnamese sections are not the English ones"
    if [len(b) for _t, b in en] != [len(b) for _t, b in vi]:
        return "the Vietnamese has another number of bullets"
    return ""


class TestEveryExplanationIsSectioned:
    def test_the_walk_finds_the_forms_explanations(self):
        assert len(list(_explanations())) > 150

    def test_every_explanation_reads_in_sections_in_both_languages(self):
        problems = {
            where: p for where, text in _explanations() if (p := _problem(text))
        }

        assert problems == {}, (
            "write it as Help(what=..., why=..., example=..., details=...): "
            f"{len(problems)} left: {problems}"
        )

    def test_the_check_bites(self):
        good = Help(what=Text("A.", "A."), why=Text("B.", "B."))
        assert _problem(good) == ""
        assert _problem(Text("One line.", "Một dòng.")) == "not sectioned (English)"
        swapped = Text("What it's for\n• B.\nWhat it is\n• A.", good.vi)
        assert _problem(swapped).startswith("opens with")
        fewer = Text(str(good), "Là gì\n• A.\nĐể làm gì\n• B.\n• C.")
        assert _problem(fewer) == "the Vietnamese has another number of bullets"

    def test_the_info_marker_knows_the_same_titles(self):
        import omnia.gui.shell.kit.assets as assets

        script = read_asset(assets.__file__, "web", "info-marker.js")
        listed = re.search(r"OMNIA_INFO_TITLES = \[(.*?)\];", script, re.S)
        assert listed is not None
        in_js = re.findall(r'"([^"]+)"', listed.group(1))
        in_python = [str(t) for _k, t in Help.TITLES] + [t.vi for _k, t in Help.TITLES]
        assert in_js == in_python
