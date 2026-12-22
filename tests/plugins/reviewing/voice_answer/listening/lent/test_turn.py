"""One answer heard for another feature (ADR-124): the prompt, then a listen, the hearing
against the one expected word, the spoken score, the verdict said when the card says verdicts,
and the outcome handed back once. The recorder, the listener, the speech model and the clip
queue are faked; timers are the bridge's."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from omnia.core.intelligence.speech.listening.turn import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.core.reviewer.spoken_answer import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    ExpectedAnswer,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.verdict import VerdictClips
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.lent import LentTurn
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    FakeBridge,
    FakeCard,
    FakeListener,
    FakeRecorder,
    FakeSTT,
)

#: An English card, its verdicts said aloud, the right one too.
SAYS = VoiceAnswerSettings(language="en", say_verdict=True, verdict_when_correct=True)


class FakeQueue:
    """Records what it is asked to say; ``hold`` keeps the callback for the test to run.

    Like ``ClipQueue``, it holds one callback at a time: a new ``play`` replaces the one
    waiting, and ``cancel`` drops it.
    """

    def __init__(self) -> None:
        self.said: list[tuple[str, ...]] = []
        self.hold = False
        self.waiting: list[Callable[[], None]] = []
        self.cancels = 0

    def play(self, paths, then) -> None:
        self.said.append(tuple(paths))
        if self.hold:
            self.waiting = [then]
        else:
            self.waiting = []
            then()

    def cancel(self) -> None:
        self.cancels += 1
        self.waiting = []

    def finish(self) -> None:
        waiting, self.waiting = self.waiting, []
        for then in waiting:
            then()


class _Rig:
    def __init__(
        self,
        tmp_path: Path,
        settings: VoiceAnswerSettings = SAYS,
        said="sturdy",
        context="",
    ) -> None:
        self.bridge = FakeBridge(FakeCard(fields={"Word": "robust"}))
        self.recorder = FakeRecorder()
        self.listener = FakeListener()
        self.stt = FakeSTT(said)
        self.queue = FakeQueue()
        self.outcomes: list[Any] = []
        reader = CardReader(settings, self.bridge)
        self.turn = LentTurn(
            self.bridge.card,
            ExpectedAnswer("sturdy", ("synonym-s.mp3",), context),
            self.outcomes.append,
            reader=reader,
            bridge=self.bridge,
            recorder=self.recorder,
            listener=self.listener,
            transcriber=lambda **_pin: self.stt,
            checker=AnswerChecker(settings, embedder=lambda: None, llm=lambda: None),
            clips=VerdictClips(tmp_path / "clips", tmp_path / "cache"),
            queue=self.queue,  # type: ignore[arg-type]
        )

    def say(self, words: str = "") -> None:
        if words:
            self.stt.text = words
        self.listener.emit(SPEECH_STARTED, 300)
        self.listener.emit(TURN_ENDED, 900)


class TestTheTurn:
    def test_the_prompt_is_said_before_it_listens(self, tmp_path):
        rig = _Rig(tmp_path)
        rig.queue.hold = True

        rig.turn.start()

        assert rig.queue.said == [("synonym-s.mp3",)]
        assert rig.listener.starts == 0
        rig.queue.finish()
        assert (rig.listener.starts, rig.recorder.starts) == (1, 1)

    def test_the_expected_word_is_right_and_scores_high(self, tmp_path):
        rig = _Rig(tmp_path)
        rig.turn.start()

        rig.say("sturdy")

        (outcome,) = rig.outcomes
        assert (outcome.heard, outcome.verdict, outcome.right) == (
            "sturdy",
            CORRECT,
            True,
        )
        assert outcome.score > 0.9
        # The speech model was hinted with that one word.
        assert rig.stt.prompts and "sturdy" in rig.stt.prompts[0]

    @pytest.mark.parametrize("heard", ["solid", "sturdier", "strong"])
    def test_any_other_word_is_wrong_even_another_form(self, tmp_path, heard):
        rig = _Rig(tmp_path)
        rig.turn.start()

        rig.say(heard)

        (outcome,) = rig.outcomes
        assert outcome.verdict == INCORRECT
        assert outcome.score < 1.0

    def test_nothing_said_in_time_is_no_answer_scoring_zero(self, tmp_path):
        rig = _Rig(tmp_path)
        rig.turn.start()

        rig.listener.emit(NO_SPEECH, 6000)

        (outcome,) = rig.outcomes
        assert (outcome.heard, outcome.score, outcome.verdict) == ("", 0.0, NO_ANSWER)

    def test_the_verdict_and_its_pause_are_said_before_the_outcome_goes_back(
        self, tmp_path
    ):
        rig = _Rig(tmp_path)
        rig.turn.start()
        rig.queue.hold = True

        rig.say("solid")

        assert rig.outcomes == []
        clip, pause = rig.queue.said[-1]
        assert Path(clip).parent == tmp_path / "clips"
        assert Path(pause).name == "silence-1000ms.wav"
        rig.queue.finish()
        assert [o.verdict for o in rig.outcomes] == [INCORRECT]

    def test_a_right_answer_is_quiet_unless_also_said_when_correct(self, tmp_path):
        rig = _Rig(tmp_path, VoiceAnswerSettings(language="en", say_verdict=True))
        rig.turn.start()

        rig.say("sturdy")

        assert rig.queue.said == [("synonym-s.mp3",)]
        assert [o.verdict for o in rig.outcomes] == [CORRECT]

    def test_no_verdict_is_said_when_the_card_says_none(self, tmp_path):
        rig = _Rig(tmp_path, VoiceAnswerSettings(language="en"))
        rig.turn.start()

        rig.say("solid")

        assert rig.queue.said == [("synonym-s.mp3",)]
        assert len(rig.outcomes) == 1

    def test_a_microphone_that_fails_ends_the_turn_with_why(self, tmp_path):
        rig = _Rig(tmp_path)
        rig.recorder.fail_start = OSError("no input device")

        rig.turn.start()

        (outcome,) = rig.outcomes
        assert "no input device" in outcome.error
        assert (outcome.score, outcome.verdict) == (0.0, NO_ANSWER)

    def test_a_cancelled_turn_hands_nothing_back(self, tmp_path):
        rig = _Rig(tmp_path)
        rig.turn.start()

        rig.turn.cancel()
        assert rig.queue.cancels == 1
        rig.say("sturdy")

        assert rig.outcomes == []
        assert not rig.turn.live

    def test_the_context_it_is_given_hints_the_speech_model(self, tmp_path):
        light = SAYS.copy(update={"hint_strength": "light"})
        rig = _Rig(tmp_path, light, context="Strong and sturdy; hard to break.")
        rig.turn.start()

        rig.say("sturdy")

        (prompt,) = rig.stt.prompts
        assert "hard to break" in prompt and "sturdy" not in prompt

    def test_another_card_on_screen_drops_the_turn(self, tmp_path):
        rig = _Rig(tmp_path)
        rig.queue.hold = True
        rig.turn.start()

        rig.bridge.card = FakeCard(cid=8)
        rig.queue.finish()

        assert rig.listener.starts == 0 and rig.outcomes == []
