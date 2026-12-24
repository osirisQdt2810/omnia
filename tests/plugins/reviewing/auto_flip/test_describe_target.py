"""What Auto Flip tells the Assistant about one deck (ADR-058): its row, or the global delays."""

from __future__ import annotations

import pytest

from omnia.core.plugin import FeatureTarget
from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin


class _Repo:
    def __init__(self, section):
        self.section = section

    def raw_section(self, _name):
        return dict(self.section)


def _describe(section, deck_id=10, note_types=()):
    target = FeatureTarget(
        deck_id=deck_id, deck="Longman", deck_note_types=tuple(note_types)
    )
    return AutoFlipPlugin().describe_target(_Repo(section), target)


class TestADeck:
    def test_no_row_gets_the_global_delays(self):
        line = _describe({"delay_question_seconds": 4, "delay_answer_seconds": 2})

        assert line == (
            "no per-deck row: the global delays apply (question 4 s, answer 2 s, then Good)"
        )

    def test_a_row_that_switches_it_off(self):
        line = _describe({"per_deck": {"10": {"enabled": False}}})

        assert line == "off on this deck: its per-deck row switches it off"

    def test_a_row_with_its_own_delays(self):
        row = {"delay_question_seconds": 6, "delay_answer_seconds": 1.5}

        line = _describe({"per_deck": {"10": row}})

        assert "own delays (question 6 s, answer 1.5 s" in line

    def test_a_row_that_defers_to_the_global_delays(self):
        line = _describe({"per_deck": {"10": {"use_global": True}}})

        assert line.startswith("its per-deck row uses the global delays (question 3 s")

    def test_semi_auto_never_flips_the_question(self):
        line = _describe({"mode": "semi_auto"})

        assert "question revealed by you (semi-auto mode)" in line

    def test_note_types_and_cards_with_a_mode_of_their_own_are_named(self):
        overrides = {
            "7": {"name": "Vocab", "values": {"mode": "semi_auto_flip"}},
            "8": {
                "name": "Basic",
                "values": {"mode": "auto"},
                "cards": {"Card 2": {"values": {"mode": "semi_auto"}}},
            },
        }

        section = {"mode": "auto", "note_type_overrides": overrides}
        line = _describe(section, note_types=("Vocab", "Basic"))

        assert line.endswith("then Good; a mode of their own on Vocab, Basic › Card 2)")
        # Another deck's note type is not this deck's business.
        assert _describe(section, note_types=("Basic",)).endswith(
            "a mode of their own on Basic › Card 2)"
        )
        assert "mode of their own" not in _describe(section, note_types=("Cloze",))

    @pytest.mark.parametrize("deck_id", [11, 20])
    def test_another_decks_row_does_not_apply(self, deck_id):
        line = _describe({"per_deck": {"10": {"enabled": False}}}, deck_id)

        assert line.startswith("no per-deck row")

    def test_a_note_type_question_gets_nothing(self):
        target = FeatureTarget(note_type="Basic")

        assert AutoFlipPlugin().describe_target(_Repo({}), target) == ""
