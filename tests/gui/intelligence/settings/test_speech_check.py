"""The playground's Pronunciation check: the take against the Expected text (pure).

The provider hub, the engines and the background runner are fakes; what the page receives is
read back from the pushes.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.base import DetailedTranscript, TimedWord
from omnia.gui.intelligence.settings.controllers.speech.speech_check import (
    MAX_EXPECTED,
    SpeechCheck,
)

EXPECTED = "I thought so"


def _heard(text: str, model: str = "small.en") -> DetailedTranscript:
    words = tuple(
        TimedWord(w, probability=0.3 if w == "taught" else 0.95) for w in text.split()
    )
    return DetailedTranscript(text, words, 0.8, "en", model)


class _Stt:
    def __init__(self, hears: dict[bytes, str], model: str) -> None:
        self.hears, self.model = hears, model
        self.calls: list[tuple[bytes, str, str]] = []

    def transcribe_detailed(self, audio, *, mime="audio/wav", language=""):
        self.calls.append((audio, mime, language))
        return _heard(self.hears.get(audio, ""), self.model)


class _Tts:
    audio_ext = "mp3"

    def __init__(self, spoken: list[str]) -> None:
        self.spoken = spoken

    def synthesize(self, text, *, lang=None, voice=None, speed=1.0):
        self.spoken.append(text)
        return b"SYNTH:" + text.encode()


class _Hub:
    def __init__(self) -> None:
        self.spoken: list[str] = []  # every text synthesised, in order

    def resolve_auto_voice(self, lang, *, reason=""):
        raise ProviderError("no Auto-detect voice")

    def tts(self, *, provider="", voice=""):
        return _Tts(self.spoken)


class _Page:
    def __init__(self, synthetic_heard: str = EXPECTED) -> None:
        self.pushed: list = []
        self.played: list[tuple[bytes, str]] = []
        self.jobs: list = []
        self.built: list[tuple[str, str]] = []
        self.stt = _Stt({b"SYNTH:" + EXPECTED.encode(): synthetic_heard}, "small.en")
        self.hub = _Hub()
        self.check = SpeechCheck(
            providers=lambda: self.hub,
            build_stt=self._build,
            push=self.pushed.append,
            run_async=lambda op, ok, failed, label: self.jobs.append((op, ok, failed)),
            play_audio=lambda data, ext: self.played.append((data, ext)),
        )

    def _build(self, provider: str, model: str):
        self.built.append((provider, model))
        return self.stt

    def finish(self) -> None:
        jobs, self.jobs = self.jobs, []
        for op, ok, failed in jobs:
            try:
                ok(op())
            except ProviderError as exc:
                failed(exc)

    def transcribed(self, text: str = "I taught so") -> None:
        self.check.expect(EXPECTED)
        self.check.heard(_heard(text), "faster_whisper", "small.en")


class TestTheCheck:
    def test_nothing_to_check_without_a_take_or_an_expected_text(self):
        page = _Page()
        assert page.check.expect(EXPECTED) is None
        page.check.heard(_heard("I taught so"), "faster_whisper", "small.en")
        assert page.check.expect("") is None

    def test_the_take_is_lined_up_against_the_expected_text(self):
        page = _Page()
        page.transcribed()
        payload = page.check.payload()
        assert payload["expected"]["score"] == "2 of 3 words heard right"
        assert payload["heard"] is None  # the playground shows the transcript itself
        assert payload["labels"]["diagnostic"] == ""  # no card's grade on this page
        (verdict,) = payload["verdicts"]
        assert verdict["word"] == "thought"

    def test_an_edited_expected_text_is_checked_again_without_transcribing(self):
        page = _Page()
        page.transcribed()
        payload = page.check.expect("I taught so")
        assert payload["expected"]["score"] == "✓ All 3 words heard right"
        assert page.stt.calls == []

    def test_compare_with_is_the_recheck(self):
        page = _Page()
        page.transcribed()
        page.check.compared(_heard(EXPECTED, "medium.en"))
        payload = page.check.payload()
        assert payload["recheck"]["title"] == "What medium.en heard:"
        (verdict,) = payload["verdicts"]
        assert verdict["kind"] == "bigger_hears"

    def test_a_new_take_keeps_the_text_but_forgets_what_was_heard(self):
        page = _Page()
        page.transcribed()
        page.check.reset()
        assert page.check.payload() is None
        page.check.heard(_heard(EXPECTED), "faster_whisper", "small.en")
        assert page.check.payload()["expected"]["text"] == EXPECTED


class TestItsSteps:
    def test_hear_it_speaks_in_the_configured_voice(self):
        page = _Page()
        page.transcribed()
        assert page.check.say("thought") == {"ok": True}
        page.finish()
        assert page.played == [(b"SYNTH:thought", "mp3")]

    def test_a_clip_is_kept_for_its_check_only(self):
        page = _Page()
        page.transcribed()
        page.check.say("thought")
        page.check.say("thought")
        page.finish()
        page.check.reset()  # a new take: its own clips, as each reviewer check has
        page.check.say("thought")
        page.finish()
        assert page.hub.spoken == ["thought", "thought"]
        assert len(page.played) == 3

    def test_hear_it_reads_as_much_as_the_expected_text_holds(self):
        page = _Page()
        page.transcribed()
        long_text = "word " * (MAX_EXPECTED // 5 + 50)
        page.check.say(long_text)
        page.finish()
        expected = page.check.expect(long_text)["expected"]["text"]
        assert page.hub.spoken == [expected]
        assert len(expected) == MAX_EXPECTED

    def test_a_clip_for_a_replaced_take_is_not_played(self):
        page = _Page()
        page.transcribed()
        page.check.say("thought")
        page.check.reset()
        page.finish()
        assert page.played == []

    def test_the_probe_asks_the_model_that_heard_the_take(self):
        page = _Page()
        page.transcribed()
        assert page.check.probe() == {"ok": True}
        assert page.pushed[-1]["busy"] == "probe"
        page.finish()
        assert page.built == [("faster_whisper", "small.en")]
        assert page.stt.calls[-1][1] == "audio/mpeg"
        (verdict,) = page.pushed[-1]["verdicts"]
        assert verdict["kind"] == "practise"

    def test_the_probe_mishearing_the_synthetic_voice_too_blames_the_model(self):
        page = _Page(synthetic_heard="I taught so")
        page.transcribed()
        page.check.probe()
        page.finish()
        (verdict,) = page.pushed[-1]["verdicts"]
        assert verdict["kind"] == "hard_for_model"

    def test_a_failed_step_is_a_line_in_the_panel(self):
        page = _Page()
        page.transcribed()

        def broken(*_args):
            raise ProviderError("no speech engine")

        page.check._build_stt = broken
        assert page.check.probe() == {"ok": False}
        assert page.pushed[-1]["error"] == "no speech engine"

    def test_one_probe_at_a_time(self):
        page = _Page()
        page.transcribed()
        page.check.probe()
        assert page.check.probe() == {"ok": False}
