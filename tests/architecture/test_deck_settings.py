"""A setting that names a deck is picked from the collection's decks, never typed as free text.

A typed deck name that does not match fails silently: the feature writes to a deck nobody looks
at. So every persisted settings field whose key or title names a deck is declared with
``renders_as="deck"`` (a full name) or ``renders_as="subdeck"`` (a sub-deck's own name), which
the forms draw with the kit's deck picker (``gui/shell/kit/web/deck-picker.js``). This walks every
persisted model loaded once the plugins and the sample features are registered, the entries of
per-note-type maps included, and fails on one drawn as a text box.
"""

from __future__ import annotations

from collections.abc import Iterator

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import ConfigField
from omnia.core.components.config.schema import schema_from_model

#: The kinds a deck setting may be drawn as.
DECK_KINDS = ("deck", "subdeck")


def _models() -> list[type[PersistedModel]]:
    """Every persisted model the add-on defines, once its plugins have registered."""
    import omnia.plugins  # noqa: F401  (registration side effect)
    from omnia.plugins.samples.sample import (
        registered_sample_features,
    )

    registered_sample_features()
    found: list[type[PersistedModel]] = []
    queue = list(PersistedModel.__subclasses__())
    while queue:
        model = queue.pop()
        if model.__module__.startswith("omnia.") and model not in found:
            found.append(model)
        queue.extend(model.__subclasses__())
    return found


def _fields() -> Iterator[tuple[str, ConfigField]]:
    for model in _models():
        for field in schema_from_model(model):
            yield f"{model.__name__}.{field.key}", field
            for entry in field.entry_fields:
                yield f"{model.__name__}.{field.key}.{entry.key}", entry


def _names_a_deck(field: ConfigField) -> bool:
    return "deck" in f"{field.key} {field.label}".lower()


class TestDeckSettings:
    def test_the_walk_finds_the_known_deck_settings(self):
        keys = {name for name, field in _fields() if _names_a_deck(field)}

        assert {
            "AddFilmSettings.parent_deck",
            "StudyPathSettings.learn_deck",
            "StudyPathSettings.tracks_deck",
            "ClipperFeatures.save_deck",
            "PhraseCheckSettings.save_deck",
        } <= keys

    def test_no_deck_setting_is_a_text_box(self):
        typed = sorted(
            name
            for name, field in _fields()
            if _names_a_deck(field) and field.kind == "text"
        )

        assert typed == [], (
            "declare these with renders_as='deck' (a full deck name) or "
            "renders_as='subdeck' (a sub-deck's own name), so they are picked: "
            f"{typed}"
        )

    def test_every_deck_kind_is_drawn_with_the_deck_picker(self):
        from omnia.gui.shell.settings.form.kinds import control_for

        drawn = {
            control_for(field) for _name, field in _fields() if field.kind in DECK_KINDS
        }

        assert drawn == {"deck_picker"}
