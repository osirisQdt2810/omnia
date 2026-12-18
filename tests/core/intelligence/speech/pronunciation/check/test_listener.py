"""``TakeListener``: each part of a take heard once for the window's life, a switch back instant,
the result handed over only while it is still wanted, and each part's time logged (fake
providers and clock, pure)."""

from __future__ import annotations

import logging

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.phonemes import (
    PhonemeTranscript,
    TimedPhoneme,
)
from omnia.core.intelligence.providers.stt.provider import DetailedTranscript, TimedWord
from omnia.core.intelligence.speech.pronunciation.check import (
    Heard,
    ListenRequest,
    TakeListener,
)


class _Words:
    name, model = "faster_whisper", "whisper-small.en"

    def __init__(self, clock) -> None:
        self.calls: list[str] = []
        self._clock, self._prompt = clock, ""

    def with_prompt(self, prompt):
        prompted = _Words(self._clock)
        prompted.calls, prompted._prompt = self.calls, prompt
        return prompted

    def transcribe_detailed(self, audio, *, mime="audio/wav", language=""):
        self.calls.append(self._prompt)
        self._clock.now += 4.8  # what a real model takes, about
        return DetailedTranscript("stove", (TimedWord("stove"),), 0.6, "en", self.model)


class _Sounds:
    model = "wav2vec2-phonemes-large"

    def __init__(self, clock, fail: bool = False) -> None:
        self.calls = 0
        self._clock, self.fail = clock, fail

    def transcribe_phonemes(
        self, audio, *, mime="audio/wav", language="", reference=""
    ):
        self.calls += 1
        self._clock.now += 1.2
        if self.fail:
            raise ProviderError("the sounds model is not running")
        return PhonemeTranscript(
            (TimedPhoneme("s"),), (), "espeak-ipa", model=self.model
        )


class _Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class _Async:
    """Runs work inline by default; ``hold`` keeps it until :meth:`finish`."""

    def __init__(self) -> None:
        self.hold = False
        self.waiting: list = []
        self.labels: list = []

    def __call__(self, op, on_success, on_failure, label=None):
        self.labels.append(label)
        job = (op, on_success, on_failure)
        if self.hold:
            self.waiting.append(job)
        else:
            self._run(job)

    def finish(self) -> None:
        jobs, self.waiting = self.waiting, []
        for job in jobs:
            self._run(job)

    @staticmethod
    def _run(job) -> None:
        op, on_success, on_failure = job
        try:
            result = op()
        except Exception as exc:
            on_failure(exc)
        else:
            on_success(result)


@pytest.fixture
def parts():
    clock = _Clock()
    run = _Async()
    words, sounds = _Words(clock), _Sounds(clock)
    listener = TakeListener(run, clock=clock)

    def request(mode="words", prompt="", sounds_model=sounds, **extra):
        return ListenRequest(
            mode=mode,
            words=words,
            words_key=("faster_whisper", "whisper-small.en"),
            audio=b"RIFF",
            mime="audio/wav",
            language="en",
            expected="serve",
            prompt=prompt,
            sounds=sounds_model,
            sounds_key=("custom:infer", "wav2vec2-phonemes-large", "cpu"),
            **extra,
        )

    class Parts:
        pass

    found = Parts()
    found.clock, found.run, found.words, found.sounds = clock, run, words, sounds
    found.listener, found.request = listener, request
    found.heard, found.failed = [], []
    found.listen = lambda req: listener.listen(
        req, found.heard.append, found.failed.append
    )
    return found


class TestParts:
    def test_a_first_look_hears_the_take_and_hands_it_over(self, parts):
        # Inline work: the result arrives through the callback, before listen returns.
        assert parts.listen(parts.request()) is None
        (heard,) = parts.heard
        assert heard.transcript.text == "stove" and heard.alignment is not None
        assert parts.words.calls == [""]

    def test_switching_back_and_forth_asks_each_model_once(self, parts):
        parts.listen(parts.request("words"))
        parts.listen(parts.request("sounds"))

        words = parts.listen(parts.request("words"))
        sounds = parts.listen(parts.request("sounds"))

        assert words is not None and words.sounds is None
        assert sounds is not None and sounds.sounds.transcript is not None
        assert (len(parts.words.calls), parts.sounds.calls) == (1, 1)

    def test_sounds_after_words_only_asks_the_sounds_model(self, parts):
        parts.listen(parts.request("words"))
        parts.run.hold = True

        assert parts.listen(parts.request("sounds")) is None
        assert len(parts.run.waiting) == 1 and parts.listener.knows_words(
            parts.request("sounds")
        )

    def test_another_prompt_is_another_hearing(self, parts):
        parts.listen(parts.request(prompt=""))
        parts.listen(parts.request(prompt="serve"))
        parts.listen(parts.request(prompt=""))

        assert parts.words.calls == ["", "serve"]

    def test_words_the_page_heard_itself_are_used(self, parts):
        transcript = DetailedTranscript("serve", (TimedWord("serve"),), 0.9, "en", "m")
        parts.listener.keep_words(
            ("faster_whisper", "whisper-small.en"), "", Heard(transcript, None, "m")
        )

        heard = parts.listen(parts.request())

        assert heard is not None and heard.transcript.text == "serve"
        assert parts.words.calls == []

    def test_no_sounds_model_says_where_with_the_words(self, parts):
        parts.listen(parts.request("words"))
        heard = parts.listen(parts.request("sounds", sounds_model=None))

        assert heard is not None and "Sounds model" in heard.sounds.error

    def test_a_new_take_forgets_everything(self, parts):
        parts.listen(parts.request())
        parts.listener.reset()

        parts.listen(parts.request())

        assert len(parts.words.calls) == 2


class TestWanted:
    def test_a_result_no_longer_wanted_is_kept_but_not_handed_over(self, parts):
        parts.run.hold = True
        parts.listen(parts.request("words", prompt="a"))
        parts.listen(parts.request("words", prompt="b"))  # picked again meanwhile

        parts.run.finish()

        assert len(parts.heard) == 1  # b's only
        assert parts.listener.cached(parts.request(prompt="a")) is not None

    def test_a_part_on_its_way_is_never_asked_twice(self, parts):
        parts.run.hold = True
        parts.listener.prefetch(parts.request("sounds"))
        parts.listen(parts.request("sounds"))

        parts.run.finish()

        assert parts.sounds.calls == 1 and len(parts.words.calls) == 1
        assert len(parts.heard) == 1

    def test_a_part_of_an_older_take_is_dropped(self, parts):
        parts.run.hold = True
        parts.listen(parts.request())
        parts.listener.reset()

        parts.run.finish()

        assert parts.heard == [] and parts.listener.cached(parts.request()) is None

    def test_a_failed_word_model_is_said(self, parts):
        def broken(*args, **kwargs):
            raise ProviderError("down")

        parts.words.transcribe_detailed = broken

        parts.listen(parts.request())

        assert [str(e) for e in parts.failed] == ["down"] and parts.heard == []

    def test_a_failed_sounds_model_is_said_once_then_asked_again(self, parts):
        failing = _Sounds(parts.clock, fail=True)
        parts.listen(parts.request("words"))

        parts.listen(parts.request("sounds", sounds_model=failing))
        parts.listen(parts.request("sounds", sounds_model=failing))

        assert "not running" in parts.heard[-1].sounds.error
        assert failing.calls == 2


class TestTimings:
    def test_each_part_and_a_cached_switch_are_logged_with_their_time(
        self, parts, caplog
    ):
        caplog.set_level(logging.INFO, logger="omnia.pronunciation")

        parts.listen(parts.request("words"))
        parts.listen(parts.request("sounds"))
        parts.listen(parts.request("words"))

        lines = [r.getMessage() for r in caplog.records]
        assert (
            "pronunciation: heard the words with whisper-small.en in 4800 ms" in lines
        )
        assert (
            "pronunciation: heard the sounds with wav2vec2-phonemes-large in 1200 ms"
            in lines
        )
        assert "pronunciation: words from the window's results in 0 ms" in lines

    def test_a_download_label_reaches_the_progress(self, parts):
        parts.listen(parts.request(label="Downloading x"))

        assert parts.run.labels == ["Downloading x"]
