"""When a gated card may be studied, from its prerequisite card (pure)."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.relations.gate import UnlockAction, UnlockGate
from omnia.plugins.reviewing.word_mastery.stages.forms import FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.memory import CardState
from tests.plugins.reviewing.word_mastery.stages.memory_fakes import (
    card_memory,
    memory_at,
)

_GATE = UnlockGate()
_POLICY = FormPolicy()


def _decide(memory, *, released=False):
    return _GATE.decide(memory, _POLICY, released=released, hold_below=0.80)


class TestUnlockGate:
    def test_locked_until_the_prerequisite_is_secure(self):
        assert _decide(memory_at(10, 0.95)) is UnlockAction.LOCK
        assert _decide(card_memory(0, 0, state=CardState.NEW)) is UnlockAction.LOCK
        assert _decide(memory_at(25, 0.90)) is UnlockAction.UNLOCK

    def test_a_released_card_is_kept_or_held_never_locked(self):
        assert _decide(memory_at(10, 0.85), released=True) is UnlockAction.KEEP
        assert _decide(memory_at(10, 0.75), released=True) is UnlockAction.HOLD
        assert (
            _decide(memory_at(30, 0.95, lapsed=True), released=True)
            is UnlockAction.HOLD
        )

    def test_the_note_types_thresholds_decide(self):
        strict = FormPolicy(secure_stability_days=60)
        assert (
            _GATE.decide(memory_at(25, 0.9), strict, released=False, hold_below=0.8)
            is UnlockAction.LOCK
        )
