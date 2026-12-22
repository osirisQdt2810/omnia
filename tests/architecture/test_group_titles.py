"""No group of a settings form opens with a row that repeats the group's title.

A group titled "Cue score penalties ›" whose first row is "Cue score penalties ⓘ" says its name
twice and buries the explanation one level down: the group IS that setting, so its ⓘ belongs on
the heading (``Group(info=...)`` in a schema form) and its children straight under it. This
walks every persisted model's form, as the deck-settings check does, the entries of per-note-type
maps included; Memory Stages' own page is checked by its script test
(``tests/gui/reviewing/memory_stage/test_page_script.py``).
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from omnia.core.components.config.fields import ConfigField
from omnia.core.components.config.schema import schema_from_model
from tests.architecture.test_deck_settings import _models


def _forms() -> Iterator[tuple[str, Sequence[ConfigField]]]:
    for model in _models():
        fields = schema_from_model(model)
        yield model.__name__, fields
        for field in fields:
            if field.entry_fields:
                yield f"{model.__name__}.{field.key}", field.entry_fields


def _first_rows(fields: Sequence[ConfigField]) -> Iterator[tuple[str, ConfigField]]:
    """Each group's heading and the first field drawn under it."""
    heading = None
    for field in fields:
        section = str(field.section or "")
        if section and section != heading:
            yield section, field
        heading = section


def _repeats(fields: Sequence[ConfigField]) -> list[str]:
    return [
        title
        for title, first in _first_rows(fields)
        if str(first.label).strip().casefold() == title.strip().casefold()
    ]


class TestGroupTitles:
    def test_no_groups_first_row_repeats_its_title(self):
        found = {name: hit for name, fields in _forms() if (hit := _repeats(fields))}

        assert found == {}, (
            "put the row's explanation on the group's heading (Group(info=...)) and drop "
            f"the row: {found}"
        )

    def test_the_check_bites(self):
        title = "Spoken score"
        fields = [
            ConfigField(key="a", label="Other", kind="bool"),
            ConfigField(key="b", label=title, kind="bool", section=title),
            ConfigField(key="c", label="Weight", kind="float", section=title),
        ]

        assert _repeats(fields) == [title]
