"""What a card's page is told, by any feature, and that the next card does not keep it."""

from __future__ import annotations

import types

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.page_facts import PageFacts

_CARD = types.SimpleNamespace(id=1)


@pytest.fixture
def show(monkeypatch):
    def go(facts: PageFacts, note_type: str, kind: str = "reviewQuestion") -> str:
        monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: note_type)
        return facts._on_card_will_show("", _CARD, kind)

    return go


class TestPageFacts:
    def test_a_part_leaves_the_others_as_they_are(self, show):
        facts = PageFacts("omniaMovie", {"Film": {"speed": 0.75}}.get, "player")

        assert show(facts, "Film") == (
            "<script>(window.omniaMovie = window.omniaMovie || {}).player = "
            '{"speed": 0.75};</script>'
        )
        assert show(facts, "Basic").endswith(".player = null;</script>")
        assert show(facts, "Basic") == ""

    def test_a_value_cannot_end_the_script(self, show):
        facts = PageFacts("omniaAny", lambda _n: {"a": "</script><b>"})

        assert show(facts, "Film").count("</script>") == 1

    def test_only_the_two_review_sides_are_told(self, show):
        assert (
            show(PageFacts("omniaAny", lambda _n: {}), "Film", "previewQuestion") == ""
        )

    def test_a_card_is_told_of_itself_beside_its_note_type(self, show):
        facts = PageFacts(
            "omniaAny",
            {"Film": {"a": 1}}.get,
            of_card=lambda card: {"card": card.id},
        )

        assert show(facts, "Film") == (
            '<script>window.omniaAny = {"a": 1, "card": 1};</script>'
        )
        assert show(facts, "Basic") == "<script>window.omniaAny = null;</script>"
