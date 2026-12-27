"""Voice Answer's spoken practice, lent to another feature: one turn, and the key-phrase check."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.speech.listening import TurnUpdate
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.practice import SpokenPractice
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.coverage import CoverageReport
from omnia.plugins.reviewing.voice_answer.matching.grading import CoverageGrader


class _Turn:
    def __init__(self) -> None:
        self.phase = "idle"
        self.calls: list[str] = []
        self.report = None

    def cancel(self):
        self.calls.append("cancel")
        self.phase = "idle"

    def press(self, report):
        self.calls.append("press")
        if self.phase == "idle":
            self.report = report
            self.phase = "listening"
            report(TurnUpdate("listening"))
        else:
            self.phase = "transcribing"


def _checker(settings=None) -> AnswerChecker:
    """Voice Answer's answer check, as the practice is lent it."""
    return AnswerChecker(
        settings or VoiceAnswerSettings(), embedder=lambda: None, llm=lambda: None
    )


def _practice(turn: _Turn, before=lambda: None) -> SpokenPractice:
    return SpokenPractice(
        lambda: turn,
        _checker().first,
        "en",
        before,
    )


class TestSpokenPractice:
    def test_a_listen_drops_voice_answers_own_take_then_presses(self):
        turn, dropped, updates = _Turn(), [], []
        practice = _practice(turn, before=lambda: dropped.append(True))

        practice.listen(updates.append)

        assert dropped == [True] and turn.calls == ["cancel", "press"]
        assert updates == [
            {"phase": "listening", "text": "", "done": False, "error": "", "note": ""}
        ]

    def test_stop_ends_only_a_turn_in_progress(self):
        turn = _Turn()
        practice = _practice(turn)
        practice.stop()
        practice.listen(lambda _u: None)
        practice.stop()
        assert turn.calls == ["cancel", "press", "press"]
        practice.cancel()
        assert turn.calls[-1] == "cancel"

    def test_the_check_says_which_key_phrases_were_said(self):
        practice = _practice(_Turn())

        found = practice.check(
            "we put a queue in front", "Use a queue.", ["a queue", "retries"]
        )

        assert found == [
            {"phrase": "a queue", "covered": True},
            {"phrase": "retries", "covered": False},
        ]

    def test_nothing_to_compare_is_no_phrases(self):
        practice = SpokenPractice(lambda: _Turn(), lambda *_a: None)
        assert practice.check("x", "", []) == []
        assert isinstance(CoverageReport(), CoverageReport)

    def test_it_is_built_on_voice_answers_settings(self):
        settings = VoiceAnswerSettings(language="en")
        model = CoverageGrader.from_settings(settings).model()
        practice = SpokenPractice.of(
            settings,
            recorder=object(),
            listener=object(),
            transcriber=lambda: None,
            check=lambda *_a: None,
            before=lambda: None,
            model=model,
        )
        assert practice._model is model, "what scores is not what hears"
        turn = practice._dictation()
        assert turn._endpointing.max_speech_ms >= 180_000
        assert turn._endpointing.start_timeout_ms >= 15_000
        assert turn._endpointing.end_silence_ms == round(
            settings.end_silence_seconds * 1000
        )

    def test_a_turn_is_heard_by_the_speech_model_of_the_card_on_screen(self):
        pins: list[dict] = []
        on_screen = [{"provider": "custom:home", "model": "tiny", "mode": ""}]
        practice = SpokenPractice.of(
            VoiceAnswerSettings(),
            recorder=object(),
            listener=object(),
            transcriber=lambda **pin: pins.append(pin) or "stt",
            check=lambda *_a: None,
            before=lambda: None,
            pin=lambda: on_screen[0],
        )
        turn = practice._dictation()

        assert turn._transcription._transcriber() == "stt"
        # Read per turn: the next card's own model (here none: Voice Answer's).
        on_screen[0] = {}
        turn._transcription._transcriber()
        assert pins == [{"provider": "custom:home", "model": "tiny", "mode": ""}, {}]


class TestHoldingATurn:
    """``hold``: a turn only its release ends, each on a pipeline of its own."""

    @staticmethod
    def _held():
        turns: list[_Turn] = []

        def turn() -> _Turn:
            turns.append(_Turn())
            return turns[-1]

        practice = SpokenPractice(
            lambda: pytest.fail("a held turn has its own pipeline"),
            _checker().first,
            held=turn,
        )
        return practice, turns

    def test_a_pause_does_not_end_it(self):
        practice = SpokenPractice.of(
            VoiceAnswerSettings(),
            recorder=object(),
            listener=object(),
            transcriber=lambda: None,
            check=lambda *_a: None,
            before=lambda: None,
        )
        held = practice._held()._endpointing
        assert held.end_silence_ms >= 180_000
        assert held.start_timeout_ms >= 180_000 and held.max_speech_ms >= 180_000
        # A live stream that sends nothing must not wait that long to be found out.
        assert practice._held()._check_input
        # listen() still ends on the learner's own pause.
        assert practice._dictation()._endpointing.end_silence_ms < 180_000

    def test_a_second_hold_releases_the_first_which_keeps_its_transcript(self):
        practice, turns = self._held()
        first, second = [], []
        practice.hold(first.append)
        turns[0].phase = "recording"

        practice.hold(second.append)

        assert turns[0].calls == ["press", "press"]
        assert turns[1].calls == ["press"]
        turns[0].report(TurnUpdate("idle", text="the first answer", done=True))
        assert first[-1]["text"] == "the first answer" and first[-1]["done"]
        assert not any(update["done"] for update in second)

    def test_a_release_with_nothing_said_ends_empty_and_sends_nothing(self):
        practice, turns = self._held()
        updates: list[dict] = []
        release = practice.hold(updates.append)

        release()
        release()

        assert turns[0].calls == ["press", "cancel"]
        assert [u["done"] for u in updates] == [False, True]
        assert updates[-1]["text"] == "" and updates[-1]["error"] == ""

    def test_cancel_drops_every_held_turn_and_late_words_are_not_told(self):
        practice, turns = self._held()
        first, second = [], []
        practice.hold(first.append)
        turns[0].phase = "recording"
        practice.hold(second.append)

        practice.cancel()

        assert [turn.calls[-1] for turn in turns] == ["cancel", "cancel"]
        assert first[-1]["done"] and second[-1]["done"]
        told = len(first)
        turns[0].report(TurnUpdate("idle", text="late", done=True))
        assert len(first) == told


class TestRecordingATurn:
    @staticmethod
    def _rig():
        made: list[_Turn] = []

        def turn() -> _Turn:
            made.append(_Turn())
            return made[-1]

        return SpokenPractice(turn, _checker().first, "en", recorded=turn), made

    def test_the_last_update_has_the_recording(self):
        practice, made = self._rig()
        updates: list[dict] = []

        release = practice.record(updates.append)
        release()
        release()  # pressed again while it is written
        made[0].report(TurnUpdate("idle", done=True, audio=b"RIFF"))

        assert made[0].calls == ["press", "press"]
        assert (updates[-1]["done"], updates[-1]["audio"]) == (True, b"RIFF")

    @pytest.mark.parametrize("other", ["record", "listen", "hold", "cancel"])
    def test_one_microphone_serves_one_turn(self, other):
        practice, made = self._rig()
        practice.record(lambda _u: None)

        if other == "cancel":
            practice.cancel()
        else:
            getattr(practice, other)(lambda _u: None)

        assert made[0].calls[-1] == "cancel"

    def test_a_practice_that_cannot_record_says_so(self):
        with pytest.raises(RuntimeError):
            _practice(_Turn()).record(lambda _u: None)

    def test_the_model_and_the_rule_are_the_cards(self):
        practice = SpokenPractice(
            _Turn,
            _checker().first,
            transcriber=lambda: "the card's model",
            judge=lambda said, answer: said == answer,
        )

        assert practice.model() == "the card's model"
        assert practice.says("home", "home") and not practice.says("x", "home")


class TestScoringWhatAnotherFeatureHeard:
    """``score``: Voice Answer's spoken score of a text, lent to the step-through."""

    @staticmethod
    def _scored(model=True) -> SpokenPractice:
        from omnia.plugins.reviewing.voice_answer.matching.grading import (
            CoverageGrader,
        )

        settings = VoiceAnswerSettings()
        return SpokenPractice(
            lambda: _Turn(),
            _checker(settings).first,
            "en",
            model=CoverageGrader.from_settings(settings).model() if model else None,
        )

    def test_every_key_phrase_said_promptly_scores_in_full(self):
        result = self._scored().score(
            "we put a cache in front of the database",
            "Put a cache in front of the database.",
            ["cache", "database"],
            latency_s=0.5,
        )

        assert result["score"] == 1.0 and result["correctness"] == 1.0
        assert [p["covered"] for p in result["phrases"]] == [True, True]
        assert result["breakdown"].endswith("= 100%")

    def test_a_missed_phrase_costs_its_share(self):
        result = self._scored().score(
            "we add a cache",
            "Put a cache in front of the database.",
            ["cache", "database"],
        )

        assert result["correctness"] == 0.5
        assert [p["phrase"] for p in result["phrases"] if not p["covered"]] == [
            "database"
        ]

    def test_a_slow_start_costs_speed(self):
        fast = self._scored().score("cache", "Use a cache.", ["cache"], latency_s=0.5)
        slow = self._scored().score("cache", "Use a cache.", ["cache"], latency_s=30)

        assert slow["score"] < fast["score"]

    def test_a_long_answer_without_key_phrases_is_scored_whole(self):
        long_answer = " ".join(["word"] * 60)

        result = self._scored().score("word", long_answer, [])

        assert result is not None and result["correctness"] == 0.0

    def test_nothing_to_grade_by_or_no_model_is_none(self):
        assert self._scored().score("x", "", []) is None
        assert self._scored(model=False).score("cache", "cache", ["cache"]) is None
