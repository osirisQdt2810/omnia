"""Sound-alikes: a one-word answer shuffled among its neighbours; anything else is Off, said
why."""

from __future__ import annotations

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HintAids,
    HintCard,
    SoundAlikeHint,
)


def _hint(expected="pounce", language="en", lookup=None, neighbours=3):
    asked = []

    def near(word, limit, lang):
        asked.append((word, limit, lang))
        return ["pounds", "bounce", "pounced", "pound"][:limit]

    hint = SoundAlikeHint(
        HintCard(expected=expected, language=language, neighbours=neighbours),
        HintAids(sound_alikes=lookup or near),
    )
    return hint, asked


def test_the_word_is_shuffled_among_its_neighbours_the_same_way_each_time():
    hint, asked = _hint()

    first = hint.prompt().text

    assert sorted(first.rstrip(".").split(", ")) == [
        "bounce",
        "pounce",
        "pounced",
        "pounds",
    ]
    assert first == hint.prompt().text and first.endswith(".")
    assert asked[0] == ("pounce", 3, "en")


def test_the_count_follows_the_setting():
    hint, _asked = _hint(neighbours=1)
    assert len(hint.prompt().text.split(", ")) == 2


def test_a_phrase_or_a_sentence_runs_as_off():
    hint, asked = _hint("pounce on")
    built = hint.prompt()
    assert built.text == "" and "not one word" in built.note and asked == []


def test_another_language_runs_as_off():
    built = _hint(language="vi")[0].prompt()
    assert built.text == "" and "English" in built.note


def test_no_neighbours_or_no_omnia_infer_runs_as_off():
    none = _hint(lookup=lambda w, n, lang: [])[0].prompt()
    assert none.text == "" and "no sound-alikes are known" in none.note

    def refuse(w, n, lang):
        raise ProviderError("omnia-infer 1.3 or newer is needed.")

    failed = _hint(lookup=refuse)[0].prompt()
    assert failed.text == "" and "1.3 or newer" in failed.note
    assert "no omnia-infer" in SoundAlikeHint(HintCard(expected="pounce")).prompt().note


class TestWhatItLacks:
    @staticmethod
    def _lacks(expected="pounce", language="en", lookup=True):
        aids = HintAids(sound_alikes=(lambda w, n, lang: []) if lookup else None)
        hint = SoundAlikeHint(HintCard(expected=expected, language=language), aids)
        return hint.missing("whisper-base")

    def test_each_missing_thing_is_named(self):
        assert self._lacks("pay off").startswith("Missing: a one-word answer.")
        assert self._lacks(language="vi").startswith("Missing: an English answer.")
        assert self._lacks(lookup=False).startswith("Missing: omnia-infer.")
        assert self._lacks() is None
