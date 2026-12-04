"""The reviewer bridge's reading of a card, over ``anki_compat`` (Anki faked)."""

from __future__ import annotations

from omnia.core import anki_compat
from omnia.plugins.voice_answer.integration.reviewer import ReviewerBridge
from tests.plugins.voice_answer.voice_fakes import FakeCard


class TestTheCardAsTheResolverReadsIt:
    def test_it_carries_the_note_type_templates_fields_and_number(self, monkeypatch):
        monkeypatch.setattr(
            anki_compat, "card_template_sources", lambda card: ("{{Back}}", "{{Front}}")
        )
        monkeypatch.setattr(anki_compat, "card_note_type_name", lambda card: "Basic")
        card = FakeCard(fields={"Front": "der Hund", "Back": "the dog"}, ord=1)

        view = ReviewerBridge().card_view(card)

        assert (view.note_type, view.front, view.back, view.ordinal) == (
            "Basic",
            "{{Back}}",
            "{{Front}}",
            1,
        )
        assert dict(view.fields) == {"Front": "der Hund", "Back": "the dog"}

    def test_a_note_type_it_cannot_read_is_blank(self, monkeypatch):
        def gone(card):
            raise KeyError("gone")

        monkeypatch.setattr(anki_compat, "card_template_sources", lambda card: ("", ""))
        monkeypatch.setattr(anki_compat, "card_note_type_name", gone)

        assert ReviewerBridge().card_view(FakeCard()).note_type == ""
