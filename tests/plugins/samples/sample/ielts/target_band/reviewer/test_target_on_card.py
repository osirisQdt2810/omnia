"""The band a card's page is told, and that the next card does not keep it."""

from __future__ import annotations

import types

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample import TargetBandFeature
from omnia.plugins.samples.sample.ielts.target_band.config import (
    TargetBandNoteType,
    TargetBandSettings,
)
from omnia.plugins.samples.sample.ielts.target_band.reviewer import TargetOnCard
from omnia.plugins.samples.sample.scope import FeatureScope

_CARD = types.SimpleNamespace(id=1)


@pytest.fixture
def show(monkeypatch):
    """Show a card of a note type; what its page gets before its own text."""
    scope = FeatureScope(
        TargetBandSettings(target="6.5"),
        {
            "Reading": TargetBandNoteType(enabled=True),
            "Writing": TargetBandNoteType(enabled=True, band="7"),
        },
    )
    on_card = TargetOnCard(scope)

    def go(note_type: str, kind: str = "reviewAnswer") -> str:
        monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: note_type)
        text = on_card._on_card_will_show("<p>", _CARD, kind)
        assert text.endswith("<p>")
        return text[: -len("<p>")]

    return go


class TestTheBandOnTheCard:
    @pytest.mark.parametrize("kind", ["reviewQuestion", "reviewAnswer"])
    @pytest.mark.parametrize(
        ("note_type", "band"), [("Reading", "6.5"), ("Writing", "7.0")]
    )
    def test_each_skill_gets_its_own_before_its_scripts_run(
        self, show, note_type, band, kind
    ):
        assert show(note_type, kind) == (
            f'<script>window.omniaIelts = {{"target": {band}}};</script>'
        )

    def test_the_next_other_card_takes_it_away_once(self, show):
        assert show("Speaking") == "", "nothing was told yet"
        show("Reading")

        assert show("Speaking") == "<script>window.omniaIelts = null;</script>"
        assert show("Speaking") == ""

    def test_a_preview_is_left_alone(self, show):
        assert show("Reading", "previewAnswer") == ""

    def test_a_card_that_cannot_be_read_is_drawn_as_it_is(self, show, monkeypatch):
        def broken(_card):
            raise RuntimeError("no note type")

        on_card = TargetOnCard(FeatureScope(TargetBandSettings()))
        monkeypatch.setattr(anki_compat, "card_note_type_name", broken)

        assert on_card._on_card_will_show("<p>", _CARD, "reviewAnswer") == "<p>"


class TestTheFeature:
    def test_it_starts_and_leaves_nothing_behind(self):
        hook = anki_compat.gui_hooks().card_will_show
        before = hook.count()
        feature = TargetBandFeature()

        feature.attach(None, FeatureScope(TargetBandSettings()))
        assert hook.count() == before + 1
        feature.detach(None)
        feature.detach(None)

        assert hook.count() == before
