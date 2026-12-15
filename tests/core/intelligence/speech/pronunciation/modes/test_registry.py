"""The Pronunciation check's modes by id: an unknown id reads as Words (ADR-010)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.speech.pronunciation.modes import (
    DEFAULT_MODE,
    MODES,
    PronunciationModeRegistry,
    SoundsMode,
    WordsMode,
)
from omnia.core.language.i18n import Text


def test_words_and_sounds_in_order_and_an_unknown_id_is_words():
    assert list(MODES) == ["words", "sounds"] and DEFAULT_MODE == "words"
    assert isinstance(MODES.create("sounds"), SoundsMode)
    assert isinstance(MODES.create("a-newer-build-s-mode"), WordsMode)
    assert isinstance(MODES.create(""), WordsMode)


def test_labels_and_help_are_bilingual_pairs():
    assert all(
        isinstance(v, Text) for v in [*MODES.labels().values(), *MODES.help().values()]
    )
    assert [cls.hears_sounds for cls in MODES.values()] == [False, True]


def test_an_id_is_taken_once_and_needed():
    registry = PronunciationModeRegistry()
    registry.register(WordsMode)
    registry.register(WordsMode)
    with pytest.raises(ValueError, match="already registered"):
        registry.register(type("Other", (WordsMode,), {}))
    with pytest.raises(ValueError, match="no mode id"):
        registry.register(type("Nameless", (WordsMode,), {"id": ""}))
