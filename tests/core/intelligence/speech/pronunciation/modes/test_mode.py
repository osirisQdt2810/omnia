"""Every registered mode keeps the contract: words always heard, with the prompt; sounds only
from a sounds model, never with a prompt (fake providers, pure)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.phonemes import (
    PhonemeTranscript,
    TimedPhoneme,
    WordPhonemes,
)
from omnia.core.intelligence.providers.stt.provider import DetailedTranscript, TimedWord
from omnia.core.intelligence.speech.pronunciation.modes import MODES, CheckModels


class _Words:
    model = "whisper-small.en"

    def __init__(self) -> None:
        self.prompts: list[str] = []
        self._prompt = ""

    def with_prompt(self, prompt):
        prompted = _Words()
        prompted.prompts, prompted._prompt = self.prompts, prompt
        return prompted

    def transcribe_detailed(self, audio, *, mime="audio/wav", language=""):
        self.prompts.append(self._prompt)
        return DetailedTranscript("stove", (TimedWord("stove"),), 0.6, "en", self.model)


class _Sounds:
    model = "wav2vec2-phonemes-large"

    def __init__(self, fail: bool = False) -> None:
        self.asked: list[dict] = []
        self.fail = fail

    def with_prompt(
        self, prompt
    ):  # pragma: no cover - a sounds model is never prompted
        raise AssertionError("a sounds model was given a prompt")

    def transcribe_phonemes(
        self, audio, *, mime="audio/wav", language="", reference=""
    ):
        self.asked.append({"language": language, "reference": reference})
        if self.fail:
            raise ProviderError("this server answered without sounds")
        return PhonemeTranscript(
            tuple(TimedPhoneme(s) for s in ["s", "t", "oʊ", "v"]),
            (WordPhonemes("serve", ("s", "ˈɜː", "v")),) if reference else (),
            "espeak-ipa",
            model=self.model,
        )


def _listen(mode_id, sounds=None, expected="serve"):
    words = _Words()
    heard = MODES.create(mode_id).listen(
        CheckModels(words, sounds),
        b"x",
        "audio/wav",
        language="en",
        expected=expected,
        prompt="Expected word: serve.",
    )
    return heard, words


@pytest.mark.parametrize("mode_id", list(MODES))
def test_every_mode_hears_the_words_with_the_take_s_prompt(mode_id):
    heard, words = _listen(mode_id, _Sounds())
    assert heard.transcript.text == "stove" and heard.alignment is not None
    assert words.prompts == ["Expected word: serve."]
    assert (heard.sounds is not None) is MODES[mode_id].hears_sounds


def test_sounds_are_asked_with_the_answer_as_reference_and_compared():
    sounds = _Sounds()
    heard, _ = _listen("sounds", sounds)
    assert sounds.asked == [{"language": "en", "reference": "serve"}]
    assert heard.sounds.model == "wav2vec2-phonemes-large" and heard.sounds.error == ""
    assert [d.sentence() for d in heard.sounds.check.diffs] == [
        "extra /t/",
        "/ɜː/ heard as /oʊ/",
    ]


def test_no_sounds_model_is_a_line_and_the_words_still_show():
    heard, _ = _listen("sounds", None)
    assert heard.transcript.text == "stove"
    assert "Sounds model" in heard.sounds.error and heard.sounds.transcript is None


def test_a_sounds_model_that_fails_is_a_line_too():
    heard, _ = _listen("sounds", _Sounds(fail=True))
    assert "without sounds" in heard.sounds.error and heard.sounds.check is None


def test_no_expected_answer_shows_the_heard_sounds_without_a_comparison():
    heard, _ = _listen("sounds", _Sounds(), expected="")
    assert heard.sounds.transcript.heard == ("s", "t", "oʊ", "v")
    assert heard.sounds.check is None
