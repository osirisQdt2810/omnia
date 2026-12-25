"""The Bias recognition levels by their stored id."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HINTS,
    STRENGTHS,
    AcousticCheck,
    AnswerHint,
    ContextHint,
    HintCard,
    HintRegistry,
    LeadInHint,
    NoHint,
    SoundAlikeHint,
    WordListHint,
)


def test_every_level_is_registered_once_by_its_id():
    assert set(HINTS) == set(STRENGTHS)
    assert {cls.strength: cls for cls in HINTS.values()} == {
        "off": NoHint,
        "acoustic": AcousticCheck,
        "light": ContextHint,
        "lead_in": LeadInHint,
        "sound_alikes": SoundAlikeHint,
        "word_list": WordListHint,
        "full": AnswerHint,
    }


def test_a_stored_level_builds_its_hint_and_an_unknown_one_full():
    card = HintCard(expected="pounce")
    assert isinstance(HINTS.build("light", card), ContextHint)
    assert isinstance(HINTS.build("a newer level", card), AnswerHint)


def test_an_id_is_taken_once():
    registry = HintRegistry()
    registry.register(NoHint)
    registry.register(NoHint)
    with pytest.raises(ValueError, match="already registered"):
        registry.register(type("Other", (NoHint,), {}))
    with pytest.raises(ValueError, match="declares no"):
        registry.register(type("Nameless", (NoHint,), {"strength": ""}))
