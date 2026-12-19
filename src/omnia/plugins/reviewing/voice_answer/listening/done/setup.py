"""How one card listens for "done" on its back, read from the settings it reads (pure).

:class:`DoneSetup` turns the ``done_*`` settings (card > note type > global) into what the
listener acts on: whether it listens at all ("Say “done” to move on", on a card answered by
voice), by itself or from a press, how long after the back's audio, each take's timings, when
it gives up for lack of speech, and the prompt the speech model is sent (the word "done", while
the scope's Bias recognition sends a prompt at all: Light, Lead-in, Sound-alikes or Full).

Two timings are not settings: a take lasts :data:`TAKE_MS` at most (a "done" is one word), and a
listen that hears nothing for :data:`REARM_MS` simply starts again (the listener keeps listening
until "done" or the idle limit).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.plugins.reviewing.voice_answer.listening.done.word import (
    DONE,
    DONE_LANGUAGE,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    PROMPTED,
    AnswerHint,
    HintCard,
    HintStrength,
    NoHint,
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.matching.answer_source import AUTO

#: The longest one take runs, from the start of speech.
TAKE_MS = 3000
#: A listen that hears no speech for this long is started again, quietly.
REARM_MS = 10_000
#: A take's timings before any settings are read.
_TAKE = Endpointing(start_timeout_ms=REARM_MS, max_speech_ms=TAKE_MS)


@dataclass(frozen=True)
class DoneSetup:
    """What one card's back does about "done".

    Attributes:
        enabled: It listens for "done" ("Say “done” to move on", and "Answer by voice").
        hands_free: Auto: it starts by itself once the back's audio has ended (Manual: on the
            first press); either way it then listens until "done".
        settle_ms: How long after that audio it starts listening.
        endpointing: Each take's timings and sensitivity.
        idle_ms: No speech for this long: listening pauses until a press.
        biased: The speech model is told to expect "done" (the scope's Bias recognition prompts).
    """

    enabled: bool = False
    hands_free: bool = True
    settle_ms: int = 1000
    endpointing: Endpointing = _TAKE
    idle_ms: int = 300_000
    biased: bool = True

    @classmethod
    def of(cls, settings: Any) -> DoneSetup:
        """The setup ``settings`` ask for (Voice Answer's, as one card reads them)."""
        return cls(
            enabled=bool(settings.done_enabled)
            and settings.answer_by_voice is not False,
            hands_free=str(settings.done_mode) == AUTO,
            settle_ms=_ms(settings.done_listen_after_seconds),
            endpointing=Endpointing(
                start_timeout_ms=REARM_MS,
                end_silence_ms=_ms(settings.done_end_silence_seconds),
                max_speech_ms=TAKE_MS,
                sensitivity=str(settings.done_sensitivity),
            ),
            idle_ms=_ms(float(settings.done_idle_minutes) * 60),
            biased=HintStrength.of(settings.hint_strength) in PROMPTED,
        )

    @property
    def hint(self) -> RecognitionHint:
        """What the speech model is told: "done" while :attr:`biased`, else nothing."""
        card = HintCard(expected=DONE, language=DONE_LANGUAGE)
        return AnswerHint(card) if self.biased else NoHint(card)


def _ms(seconds: float) -> int:
    return max(0, round(float(seconds) * 1000))
