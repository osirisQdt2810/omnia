"""Early accept on the question, headless: a short answer right at a short pause ends the take
at once and is delivered as any take; a wrong one never ends it; sentences, a card's own page,
a slow or untimed speech model and the answer side are never heard early.

The listener, the recorder and the speech model are faked: a test says when speech starts, what
audio arrives, and where the short pauses fall; the model answers each call from a script.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.intelligence.speech.listening.pipelines import TranscriptionSpeed
from omnia.core.intelligence.speech.listening.turn import (
    PAUSED,
    SILENCE,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.hands_free import (
    HandsFreeController,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.panel.view import IDLE, RECORDING
from tests.core.intelligence.speech.listening.synthetic import MONO_16K, tone
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    SETTLE_MS,
    FakeBridge,
    FakeCard,
    FakeGate,
    FakeListener,
    FakeRecorder,
    FakeSTT,
    FakeVoiceInput,
)

AUTO = VoiceAnswerSettings(mode="auto", listen_again_seconds=0)
#: Voice Answer's own speech model, as the speed knows it (no note type pins one).
OWN_MODEL = TranscriptionSpeed.model_of({})
#: A word card: its answer is one word.
WORD = {"Front": "To leap on suddenly", "Back": "pounce"}
#: A card answered with a sentence and its key phrases.
SENTENCE = {
    "Front": "Why train staff?",
    "Back": "Training pays off in the long run.",
    "KeyPhrases": "pay off || in the long run",
}


class _Script(FakeSTT):
    """A speech model that hears, call by call, what the script says (then the last again)."""

    def __init__(self, *heard: str) -> None:
        super().__init__(heard[-1])
        self.script = list(heard)

    def transcribe(self, audio: bytes, *, mime="audio/wav", language=""):
        if self.script:
            self.text = self.script.pop(0)
        return super().transcribe(audio, mime=mime, language=language)


class _Rig:
    """A hands-free controller on a card whose note has ``fields``, its speech model last
    timed at ``seconds`` (None: never)."""

    def __init__(
        self,
        stt: FakeSTT,
        *,
        fields: Optional[dict[str, str]] = None,
        seconds: Optional[float] = 0.1,
        box: bool = False,
        voice_input: Optional[FakeVoiceInput] = None,
    ) -> None:
        self.bridge = FakeBridge(FakeCard(fields=fields or WORD), box=box)
        self.recorder = FakeRecorder()
        self.listener = FakeListener()
        self.stt = stt
        self.speed = TranscriptionSpeed(lambda: 0.0)
        if seconds is not None:
            self.speed.record(OWN_MODEL, seconds)
        #: Each take handed to the Pronunciation check: ``(card id, audio)``.
        self.kept: list[tuple[int, bytes]] = []
        self.controller = HandsFreeController(
            AUTO,
            bridge=self.bridge,
            recorder=self.recorder,
            transcriber=lambda **_pin: self.stt,
            checker=AnswerChecker(AUTO, embedder=lambda: None, llm=lambda: None),
            listener=self.listener,
            gate=FakeGate(),
            voice_input=voice_input,
            on_take=lambda card_id, audio, *_rest: self.kept.append((card_id, audio)),
            speed=self.speed,
        )

    @property
    def phase(self) -> str:
        return self.controller.phase

    @property
    def armed(self) -> bool:
        return self.listener.on_audio is not None

    def listen(self) -> None:
        """The question shows, its audio over: the microphone opens."""
        self.bridge.side_value = "question"
        self.controller.on_question(self.bridge.card)
        self.bridge.fire_timers(SETTLE_MS)
        self.bridge.timers.clear()

    def speak(self, ms: int = 500) -> None:
        """Speech starts (once), and ``ms`` of it arrives."""
        if self.phase != RECORDING:
            self.listener.emit(SPEECH_STARTED, 300)
        if self.listener.on_audio is not None:
            self.listener.on_audio(tone(ms, -20.0), MONO_16K)

    def short_pause(self, at_ms: int = 1100) -> None:
        self.listener.emit(PAUSED, at_ms)

    def end(self) -> None:
        self.listener.emit(TURN_ENDED, 2500, SILENCE)

    def heard(self) -> str:
        result = self.controller.result_for(self.bridge.card)
        return result.transcript if result is not None else ""


class TestEarlyAccept:
    def test_a_right_answer_ends_the_take_at_its_first_short_pause(self):
        rig = _Rig(_Script("Pounce."))
        rig.listen()
        assert rig.armed and rig.listener.endpointing.pause_ms == 300

        rig.speak()
        rig.short_pause()

        assert rig.phase == IDLE and not rig.listener.listening
        assert rig.heard() == "Pounce"
        # Heard once, from the start of the take: the whole recording is not heard again.
        ((audio, _how),) = rig.stt.calls
        assert audio.startswith(b"RIFF") and len(audio) - 44 == 500 * 16 * 2

    def test_the_pronunciation_check_keeps_the_whole_recording(self):
        rig = _Rig(_Script("pounce"))
        rig.listen()

        rig.speak()
        rig.short_pause()

        assert rig.kept == [(7, b"RIFF-audio")] and rig.recorder.stops == 1

    def test_a_recorder_that_fails_leaves_the_take_so_far_for_the_check(self):
        rig = _Rig(_Script("pounce"))
        rig.recorder.error = "the file could not be written"
        rig.listen()

        rig.speak()
        rig.short_pause()

        ((card_id, audio),) = rig.kept
        assert card_id == 7 and audio.startswith(b"RIFF") and rig.heard() == "pounce"

    def test_a_typing_box_gets_it_typed_as_any_answer(self):
        rig = _Rig(_Script("pounce"), box=True)
        rig.bridge.expected_typed = "pounce"
        rig.listen()

        rig.speak()
        rig.short_pause()

        result = rig.controller.result_for(rig.bridge.card)
        assert result is not None and result.typed and result.transcript == "pounce"


class TestAWrongAnswerNeverEndsTheTake:
    def test_a_wrong_partial_keeps_listening(self):
        rig = _Rig(_Script("pounced", "pounced"))
        rig.listen()

        rig.speak()
        rig.short_pause()

        assert rig.phase == RECORDING and rig.listener.listening
        assert rig.controller.result_for(rig.bridge.card) is None

        rig.end()  # judged as ever once the take ends
        assert rig.heard() == "pounced" and len(rig.stt.calls) == 2

    def test_a_right_answer_after_a_wrong_partial_ends_it_at_the_next_pause(self):
        rig = _Rig(_Script("bounce", "Bounce, no, pounce."))
        rig.listen()

        rig.speak()
        rig.short_pause(1100)
        rig.speak()
        rig.short_pause(2000)

        assert rig.phase == IDLE and len(rig.stt.calls) == 2
        # Delivered as the final answer would be: the matched words.
        assert rig.heard() == "pounce"

    def test_one_interim_at_a_time(self):
        rig = _Rig(_Script("pounced", "pounce"))
        rig.bridge.defer = True
        rig.listen()

        rig.speak()
        rig.short_pause(1100)
        rig.speak()
        rig.short_pause(2000)  # the first still runs: skipped

        assert len(rig.bridge.deferred) == 1
        rig.bridge.run_deferred()
        assert rig.phase == RECORDING  # "pounced": on it goes
        rig.speak()
        rig.short_pause(2600)  # free again
        rig.bridge.run_deferred()
        assert rig.phase == IDLE and rig.heard() == "pounce"


class TestNeverHeardEarly:
    def test_a_sentence_answer_waits_for_the_end_pause(self):
        rig = _Rig(_Script("Training pays off in the long run."), fields=SENTENCE)
        rig.listen()

        rig.speak()
        rig.short_pause()

        assert not rig.armed and rig.listener.endpointing.pause_ms == 0
        assert rig.phase == RECORDING and rig.stt.calls == []
        rig.end()
        assert rig.heard() == "Training pays off in the long run"

    def test_a_slow_speech_model_is_never_asked(self):
        rig = _Rig(_Script("pounce"), seconds=2.0)
        rig.listen()

        rig.speak()
        rig.short_pause()

        assert not rig.armed and rig.stt.calls == [] and rig.phase == RECORDING

    def test_an_untimed_model_waits_for_one_whole_take_to_time_it(self):
        rig = _Rig(_Script("pounce"), seconds=None)
        rig.listen()
        assert not rig.armed

        rig.speak()
        rig.end()  # a whole take, timed (instant here)
        rig.listen()

        assert rig.armed

    def test_a_card_its_own_page_answers_is_left_to_the_page(self):
        voice_input = FakeVoiceInput()
        voice_input.expect(7, object())
        rig = _Rig(_Script("pounce"), voice_input=voice_input)

        rig.listen()

        assert not rig.armed

    def test_the_answer_side_is_never_heard_early(self):
        rig = _Rig(_Script("pounce"))
        rig.bridge.side_value = "answer"

        rig.controller.toggle()  # a press on the back: a take as ever

        assert not rig.armed
