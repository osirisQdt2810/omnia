"""The move: re-planned in the op, refused when the decks changed since the preview."""

from __future__ import annotations

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.shared_features.study_path.decks import (
    DeckLayout,
    DeckMover,
    DeckOrganiser,
    StalePlanError,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    PathSnapshot,
    Role,
)
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import card

STAGES = {Role.LEARN: "1 Learn", Role.PRACTICE: "2 Practice", Role.MOCK: "3 Mock"}
DECKS = {2: "Prep::Serving", 4: "Prep::Serving::2 Practice"}


@pytest.fixture
def moved(monkeypatch) -> list:
    calls: list = []
    monkeypatch.setattr(
        anki_compat,
        "move_cards_to_decks",
        lambda col, moves, *, undo_label: calls.append((dict(moves), undo_label))
        or "changes",
    )
    return calls


def _mover(snapshot: PathSnapshot) -> DeckMover:
    organiser = DeckOrganiser(DeckLayout("Prep", STAGES))
    return DeckMover(lambda _col: snapshot, organiser)


class TestDeckMover:
    def test_moves_the_confirmed_plan_in_one_step(self, moved):
        practice = card(Role.PRACTICE, home_deck_id=2)
        snapshot = PathSnapshot(cards=(practice,), decks=DECKS)
        expected = DeckOrganiser(DeckLayout("Prep", STAGES)).plan(snapshot).fingerprint

        assert _mover(snapshot).apply(object(), expected) == "changes"
        assert moved == [
            ({"Prep::Serving::2 Practice": [practice.card_id]}, DeckMover.UNDO_LABEL)
        ]

    def test_a_stale_plan_moves_nothing(self, moved):
        snapshot = PathSnapshot(
            cards=(card(Role.PRACTICE, home_deck_id=2),), decks=DECKS
        )

        with pytest.raises(StalePlanError, match="review the new list"):
            _mover(snapshot).apply(object(), "0" * 40)

        assert moved == []
