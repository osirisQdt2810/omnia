"""Tape & Notebook's settings, as the card's page is told them."""

from __future__ import annotations

import re

import pytest

from omnia.plugins.samples.sample.dictation_notebook.tape.config import (
    TapeNotebookNoteType,
)
from tests.conftest import REPO_ROOT

#: The names the page knows the settings by, and those of the card's own defaults.
_NAMES = {
    "write": "WRITE",
    "check": "CHECK",
    "tries": "TRIES",
    "blanks": "BLANKS",
    "hint": "HINT_AFTER",
    "opens": "OPENS",
    "next": "NEXT_LINE",
    "speed": "SPEED",
    "back": "BACK_SECONDS",
    "key": "KEY_PHRASE",
    "vi": "VIETNAMESE",
    "fit": "PICTURE_ANSWER",
    "look": "DARK_LOOK",
}


class TestOnThePage:
    def test_the_defaults_are_the_cards_own(self):
        card = (REPO_ROOT / "docs/samples/dictation-notebook/sample.md").read_text(
            "utf-8"
        )
        cfg = dict(re.findall(r'^    ([A-Z_]+): "?([\w.]+)"?,', card, re.M))
        told = TapeNotebookNoteType().on_page()

        assert {name: str(value).lower() for name, value in told.items()} == {
            name: cfg[own] for name, own in _NAMES.items()
        }

    @pytest.mark.parametrize(
        ("stored", "name"),
        [
            ({"write": "some"}, "write"),
            ({"tries": "7"}, "tries"),
            ({"speed": "9"}, "speed"),
            ({"picture": "?"}, "fit"),
            ({"dark_look": "neon"}, "look"),
        ],
    )
    def test_a_value_another_build_wrote_leaves_the_card_its_own(self, stored, name):
        assert name not in TapeNotebookNoteType(**stored).on_page()


class TestMoreWords:
    def test_only_beside_the_key_phrases(self):
        assert TapeNotebookNoteType().grows
        assert not TapeNotebookNoteType(more_words=False).grows
        assert not TapeNotebookNoteType(write="every").grows
