"""Early accept on the back, headless: "done", an item or a short answer said again right at a
short pause ends the take at once; a wrong one never ends it (and is no try); a sentence
answer, and a slow speech model, are never heard early; over the back's own audio (TODO 77) an
early take waits for the audio as any take that ends the listen.

The recorder, the listener, the gate and the speech model are faked; the model answers each
call from a script, and timers are the bridge's, fired by hand.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from omnia.core.intelligence.speech.listening.pipelines import (
    InterimPass,
    TranscriptionSpeed,
)
from omnia.core.intelligence.speech.listening.turn import (
    PAUSED,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    VerdictClips,
)
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.moving_on import (
    MEDIA_GRACE_MS,
    BackListener,
)
from omnia.plugins.reviewing.voice_answer.listening.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.panel.record_button import RecordButton
from omnia.plugins.reviewing.voice_answer.panel.view import (
    IDLE,
    LISTENING,
    RECORDING,
    WAITING,
)
from tests.core.intelligence.speech.listening.synthetic import MONO_16K, tone
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    FakeBridge,
    FakeGate,
    FakeListener,
    FakeRecorder,
    FakeSTT,
)

DONE = VoiceAnswerSettings(done_enabled=True)
AGAIN = VoiceAnswerSettings(say_again_when_wrong=True, move_on_when_right=True)
SETTLE_MS = round(DONE.done_listen_after_seconds * 1000)
_SAID = {v: {n for n, _w in words} for v, words in VerdictClips.WORDS.items()}
#: The pounce card's answer, and a sentence answered with its key phrases.
WORD = ModelAnswer("pounce")
SENTENCE = ModelAnswer(
    "Training pays off in the long run.", ("pay off", "in the long run")
)


class _Script(FakeSTT):
    """A speech model that hears, call by call, what the script says (then the last again)."""

    def __init__(self, *heard: str) -> None:
        super().__init__(heard[-1])
        self.script = list(heard)

    def transcribe(self, audio: bytes, *, mime="audio/wav", language=""):
        if self.script:
            self.text = self.script.pop(0)
        return super().transcribe(audio, mime=mime, language=language)


class _Button(RecordButton):
    def draw(self, state=None) -> str:
        return ""

    def push(self, state) -> None:
        """What the 🎤 says is not followed here."""


class _Rig:
    """The back's listener on card 7, its speech model last timed at ``seconds``."""

    def __init__(
        self,
        settings: VoiceAnswerSettings,
        stt: FakeSTT,
        *,
        first: Optional[str] = None,
        answer: ModelAnswer = WORD,
        seconds: float = 0.1,
        private: bool = False,
    ) -> None:
        self.bridge = FakeBridge(side="answer")
        self.gate = FakeGate()
        self.listener = FakeListener()
        self.stt = stt
        speed = TranscriptionSpeed(lambda: 0.0)
        speed.record(TranscriptionSpeed.model_of({}), seconds)
        checker = AnswerChecker(settings, embedder=lambda: None, llm=lambda: None)
        self.first = None if first is None else _first(checker, first, answer)
        self.done = BackListener(
            settings,
            bridge=self.bridge,
            card=CardReader(settings, self.bridge),
            recorder=FakeRecorder(),
            listener=self.listener,
            gate=self.gate,
            transcriber=lambda **_pin: self.stt,
            button=_Button(),
            checker=checker,
            result_for=lambda _card: self.first,
            clips=VerdictClips(Path("clips"), Path("cache")),
            private_output=lambda: private,
            interim=InterimPass(self.bridge.run_in_background, speed),
        )

    @property
    def armed(self) -> bool:
        return self.listener.on_audio is not None

    def listen(self) -> None:
        """The back shows; once its audio and "Start listening after" are over, it listens."""
        self.done.on_answer(self.bridge.card)
        self.bridge.fire_timers(SETTLE_MS)

    def speak(self) -> None:
        """Speech (it starts once), and half a second of it."""
        if self.done.phase != RECORDING:
            self.listener.emit(SPEECH_STARTED, 300)
        if self.listener.on_audio is not None:
            self.listener.on_audio(tone(500, -20.0), MONO_16K)

    def short_pause(self) -> None:
        self.listener.emit(PAUSED, 1100)

    def clip_plays(self) -> None:
        self.gate.audio_starts()
        self.gate.audio_ends()


def _first(checker: AnswerChecker, heard: str, answer: ModelAnswer) -> VoiceResult:
    report = checker.first(heard, answer, "en")
    return VoiceResult.taken(
        7, heard, None, report=report, answer=answer, language="en"
    )


def _played(rig: _Rig) -> list[str]:
    return [Path(path).name for path in rig.bridge.played]


class TestDone:
    def test_done_at_the_first_short_pause_moves_on_at_once(self):
        rig = _Rig(DONE, _Script("Done."))
        rig.listen()
        assert rig.armed and rig.listener.endpointing.pause_ms == 300

        rig.speak()
        rig.short_pause()

        assert rig.bridge.default_answers == 1 and rig.done.phase == IDLE
        assert len(rig.stt.calls) == 1  # never heard again once over

    def test_another_word_never_ends_the_take(self):
        rig = _Rig(DONE, _Script("don", "dawn"))
        rig.listen()

        rig.speak()
        rig.short_pause()

        assert rig.done.phase == RECORDING and rig.listener.listening
        rig.listener.emit(TURN_ENDED, 2000)  # judged as ever once it ends
        assert rig.bridge.default_answers == 0
        assert rig.bridge.tooltips == ["Say “done” to go on — heard: “dawn”"]

    def test_done_after_another_word_ends_it_at_the_next_pause(self):
        rig = _Rig(DONE, _Script("um", "um, done"))
        rig.listen()

        rig.speak()
        rig.short_pause()
        rig.speak()
        rig.short_pause()

        assert rig.bridge.default_answers == 1 and len(rig.stt.calls) == 2

    def test_a_slow_speech_model_is_never_asked(self):
        rig = _Rig(DONE, _Script("done"), seconds=1.5)
        rig.listen()

        rig.speak()
        rig.short_pause()

        assert not rig.armed and rig.stt.calls == [] and rig.done.phase == RECORDING


class TestSayItAgain:
    def test_a_right_answer_at_a_short_pause_says_correct_and_moves_on(self):
        rig = _Rig(AGAIN, _Script("pounce"), first="pounds")
        rig.listen()
        assert rig.done.phase == LISTENING and rig.armed

        rig.speak()
        rig.short_pause()

        assert _played(rig)[0] in _SAID[CORRECT]
        rig.clip_plays()
        rig.bridge.fire_timers(MEDIA_GRACE_MS)
        assert rig.bridge.default_answers == 1

    def test_a_wrong_partial_is_no_try(self):
        settings = VoiceAnswerSettings(
            say_again_when_wrong=True, move_on_when_right=True, say_again_tries=1
        )
        rig = _Rig(settings, _Script("bounce", "bounce, pounce"), first="pounds")
        rig.listen()

        rig.speak()
        rig.short_pause()  # wrong: not a miss, so the one try is still there
        assert rig.done.phase == RECORDING and rig.bridge.played == []
        rig.speak()
        rig.short_pause()

        assert _played(rig)[0] in _SAID[CORRECT]

    def test_a_sentence_answer_waits_for_the_end_pause(self):
        rig = _Rig(
            AGAIN,
            _Script("Training pays off in the long run."),
            first="Training is good.",
            answer=SENTENCE,
        )
        rig.listen()

        rig.speak()
        rig.short_pause()

        assert not rig.armed and rig.listener.endpointing.pause_ms == 0
        assert rig.stt.calls == [] and rig.done.phase == RECORDING


class TestOverTheBacksAudio:
    def test_an_early_take_over_the_audio_waits_for_it_to_end(self):
        rig = _Rig(AGAIN, _Script("pounce"), first="pounds", private=True)
        rig.gate.audio_starts()  # the back's own audio plays as it shows
        rig.done.on_answer(rig.bridge.card)
        rig.bridge.fire_all_timers()
        assert rig.done.phase == LISTENING and rig.armed

        rig.speak()
        rig.short_pause()

        # Right, over the audio: nothing said over it, and the card goes on once it ends.
        assert rig.done.phase == WAITING and rig.bridge.played == []
        assert rig.bridge.default_answers == 0
        rig.gate.audio_ends()
        rig.bridge.fire_all_timers()
        assert rig.bridge.default_answers == 1 and rig.done.phase == IDLE
