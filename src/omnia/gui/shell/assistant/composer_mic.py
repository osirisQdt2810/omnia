"""The composer's microphone: one spoken question → the question box, to edit and send.

Speech to text only: the Assistant never speaks its answer. One press listens, and the turn
ends by itself after a pause (hands-free, ADR-045's endpointing) or at a second press; where the
live input cannot open, the second press is what ends it. The transcript is put in the box, not
sent: the learner reads it, fixes a misheard word and presses Enter.

The turn is the speech input seam's (:class:`~omnia.core.intelligence.speech.listening.DictationPipeline`), so it works
whether or not Voice Answer is switched on. The speech provider is the Assistant's own choice
for speech (its Model section), else Omnia's default speech provider. The language is left to the provider
to detect: a learner asks in English or Vietnamese, often both in one sentence.

Main thread only (Anki's recorder is a Qt object).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening import DictationPipeline, TurnUpdate
from omnia.core.intelligence.speech.listening.pipelines.dictation import (
    LISTENING,
    RECORDING,
    TRANSCRIBING,
)
from omnia.core.language.i18n import t

logger = get_logger("assistant")


class ComposerMic:
    """Drives one spoken turn for the composer (see the module docstring).

    Args:
        transcriber: Builds the speech-to-text provider (the Assistant's provider view).
        push: Sends ``("mic", payload)`` to the page.
        turn: The spoken turn; one on Anki's recorder by default (built on first press).
    """

    def __init__(
        self,
        transcriber: Callable[[], Any],
        push: Callable[[str, dict[str, Any]], None],
        *,
        turn: Optional[DictationPipeline] = None,
    ) -> None:
        self._transcriber = transcriber
        self._push = push
        self._turn = turn

    def press(self) -> dict[str, Any]:
        """The microphone was pressed: listen, or end the turn early."""
        try:
            turn = self._dictation()
        # Boundary: no recorder on this platform is a message, not a crash.
        except Exception as exc:
            logger.warning("assistant: no microphone: %s", exc)
            return {"error": str(exc)}
        turn.press(self._on_update)
        return {"phase": turn.phase}

    def cancel(self) -> None:
        """Drop the turn in progress (Esc, or the page going)."""
        if self._turn is not None:
            self._turn.cancel()

    def _dictation(self) -> DictationPipeline:
        if self._turn is None:
            self._turn = DictationPipeline.in_anki(self._transcriber)
        return self._turn

    def _on_update(self, update: TurnUpdate) -> None:
        self._push(
            "mic",
            {
                "phase": update.phase,
                "text": update.text,
                "done": update.done,
                "error": update.error,
                "note": update.note,
                "label": self._label(update.phase),
            },
        )

    @staticmethod
    def _label(phase: str) -> str:
        if phase == LISTENING:
            return t(
                "Listening… ask your question; it ends when you pause.",
                "Đang nghe… hãy nói câu hỏi; sẽ dừng khi bạn ngừng nói.",
            )
        if phase == RECORDING:
            return t(
                "Recording… press the microphone to stop.",
                "Đang ghi âm… nhấn micro để dừng.",
            )
        if phase == TRANSCRIBING:
            return t("Transcribing…", "Đang chép lời…")
        return ""
