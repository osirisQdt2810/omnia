"""What a deck picker's Add deck… asks Python for (gui/shell/kit/deck_creator.py)."""

from __future__ import annotations

import pytest

from omnia.gui.shell.kit.deck_creator import DeckCreator


class TestTheName:
    @pytest.mark.parametrize(
        ("typed", "clean"),
        [
            ("Reading", "Reading"),
            ("  Reading :: Fixes ", "Reading::Fixes"),
            ("A::B::C", "A::B::C"),
        ],
    )
    def test_spaces_around_the_parts_are_dropped(self, typed, clean):
        assert DeckCreator.clean(typed) == clean

    @pytest.mark.parametrize(
        "typed", ["", "  ", "A::", "::A", "A::::B", None, 7, "x" * 201]
    )
    def test_what_is_no_deck_name_is_refused(self, typed):
        assert DeckCreator.clean(typed) == ""


class TestCreating:
    def test_the_deck_is_made_and_its_stored_name_answered(self):
        made = []

        def make(name: str) -> str:
            made.append(name)
            return name.upper()

        answer = DeckCreator(make).create({"name": "Reading :: Fixes"})

        assert made == ["Reading::Fixes"]
        assert answer == {"name": "READING::FIXES"}

    def test_a_bad_name_is_said_and_nothing_made(self):
        def make(_name: str) -> str:
            raise AssertionError("must not be made")

        answer = DeckCreator(make).create({"name": "A::"})

        assert "every part needs words" in answer["error"]

    def test_a_failure_is_said_not_raised(self):
        def make(_name: str) -> str:
            raise RuntimeError("collection closed")

        answer = DeckCreator(make).create({"name": "Reading"})

        assert answer["error"] == "Could not create the deck: collection closed"
