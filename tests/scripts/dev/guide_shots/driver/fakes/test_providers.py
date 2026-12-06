"""Tests for the canned providers: who hears what, which reply is written, and the shadows.

A guide's Pronunciation-check pictures depend on three different models hearing three different
things from the same script, and the Smart Notes pictures on each field getting its own reply:
these are the choices checked here, and that a shadow reads like the provider it replaces.
"""

from __future__ import annotations

from typing import Any, ClassVar

from omnia.core.providers.base import REMOTE
from omnia.core.providers.llm.base import LLMProvider, PromptParts
from omnia.core.providers.stt.base import STTProvider
from scripts.dev.guide_shots.driver.fakes import silent_wav
from scripts.dev.guide_shots.driver.fakes.providers import (
    TAKE_MODEL,
    CannedProvider,
    CannedScript,
    CannedSpeech,
    CannedTTS,
    is_voice_clip,
)

_TAKE = CannedSpeech("I eat breakfast", (("I", 0.9), ("eat", 0.6), ("breakfast", 0.9)))
_RECHECK = CannedSpeech("I have breakfast")
_VOICE = CannedSpeech("I have breakfast every day")


class TestWhoHearsWhat:
    def test_the_grading_model_hears_the_take(self):
        script = CannedScript(take=_TAKE, recheck=_RECHECK, voice=_VOICE)

        assert script.heard(silent_wav(), TAKE_MODEL) == _TAKE

    def test_another_model_hears_the_recheck(self):
        script = CannedScript(take=_TAKE, recheck=_RECHECK, voice=_VOICE)

        assert script.heard(silent_wav(), "medium") == _RECHECK

    def test_any_model_hears_the_synthetic_voice_as_the_voice(self):
        script = CannedScript(take=_TAKE, recheck=_RECHECK, voice=_VOICE)
        clip = CannedTTS.from_config({}).synthesize("I have breakfast every day")

        assert is_voice_clip(clip) and not is_voice_clip(silent_wav())
        assert script.heard(clip, "medium") == _VOICE

    def test_without_a_recheck_or_a_voice_everyone_hears_the_take(self):
        script = CannedScript(take=_TAKE)

        assert script.heard(silent_wav(), "medium") == _TAKE
        assert script.heard(CannedTTS.from_config({}).synthesize("x"), "") == _TAKE

    def test_heard_words_are_timed_in_order_with_their_probabilities(self):
        words = _TAKE.timed_words()

        assert [(w.text, w.probability) for w in words] == list(_TAKE.words)
        assert [w.start for w in words] == sorted(w.start for w in words)

    def test_a_steps_speech_reads_from_its_json(self):
        assert CannedSpeech.of("hello there") == CannedSpeech("hello there")
        assert CannedSpeech.of({"transcript": "hi", "words": [["hi", 0.5]]}) == (
            CannedSpeech("hi", (("hi", 0.5),))
        )


class TestWhatIsWritten:
    def test_the_first_matching_reply_wins_and_the_default_takes_the_rest(self):
        script = CannedScript(
            reply="default",
            replies=[("definition", "a meaning"), ("example", "a sentence")],
        )

        assert script.reply_to("Give a short definition of {Word}.") == "a meaning"
        assert script.reply_to("Write one example sentence.") == "a sentence"
        assert script.reply_to("Translate it.") == "default"


class _RealSTT(STTProvider):
    """A provider whose constructor needs a key, as a real one does."""

    name = "RealSTT"
    locality = REMOTE
    offered_models: ClassVar[tuple[str, ...]] = ("tiny", "large")

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    @classmethod
    def from_config(cls, config: dict[str, Any], http: Any = None) -> _RealSTT:
        return cls(config["api_key"])

    def transcribe(self, audio: bytes, *, mime: str = "", language: str = "") -> Any:
        raise AssertionError("the network was reached")

    @classmethod
    def describe(cls) -> str:
        return "a real provider"


class _RealLLM(LLMProvider):
    name = "RealLLM"

    def generate_text(self, prompt: str, **kwargs: Any) -> str:
        raise AssertionError("the network was reached")

    def stream_text(self, parts: PromptParts, **kwargs: Any) -> Any:
        raise AssertionError("the network was reached")


class TestAShadow:
    def test_it_reads_like_the_real_class_everywhere_but_its_input_and_output(self):
        shadow = CannedScript.shadow_of(_RealSTT, "stt")

        assert issubclass(shadow, _RealSTT) and shadow.__name__ == "_RealSTT"
        assert (shadow.name, shadow.locality, shadow.offered_models) == (
            "RealSTT",
            REMOTE,
            ("tiny", "large"),
        )
        assert shadow.describe() == "a real provider"

    def test_it_is_built_without_a_key_and_hears_the_script(self):
        CannedProvider.play(CannedScript(take=_TAKE, recheck=_RECHECK))
        try:
            stt = CannedScript.shadow_of(_RealSTT, "stt").from_config(
                {"model": "large"}
            )

            assert stt.model == "large" and stt.pending_download() == ""
            assert stt.transcribe_detailed(silent_wav()).text == _RECHECK.transcript
        finally:
            CannedProvider.play(CannedScript())

    def test_a_shadowed_text_model_streams_the_reply_whole(self):
        CannedProvider.play(CannedScript(reply="one two three"))
        try:
            llm = CannedScript.shadow_of(_RealLLM, "llm").from_config({})
            pieces = [c.text for c in llm.stream_text(PromptParts("a", "b"))]

            assert "".join(pieces) == "one two three" and len(pieces) == 3
            assert llm.generate_image("a cat")[:8] == b"\x89PNG\r\n\x1a\n"
        finally:
            CannedProvider.play(CannedScript())
