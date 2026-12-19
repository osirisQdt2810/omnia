"""The composer's microphone: one spoken question → the question box, to edit and send.

Speech to text only: the Assistant never speaks its answer. One press listens, and the turn
ends by itself after a pause (hands-free, ADR-045's endpointing) or at a second press; where the
live input cannot open, the second press is what ends it. The transcript is put in the box, not
sent: the learner reads it, fixes a misheard word and presses Enter.

Two ways to take the question, chosen at each press (:class:`~.live_transcription.
LiveTranscription`, ADR-120):

* **live** (:class:`~omnia.core.intelligence.speech.listening.StreamingDictationPipeline`): the
  words appear in the box while the learner speaks, tentative, and the final pass replaces them
  when the turn ends; Esc ends it too, keeping what was said;
* **whole** (:class:`~omnia.core.intelligence.speech.listening.DictationPipeline`, as before):
  the question is recorded and transcribed once it is finished; Esc drops it.

The label says which, and why a question is not live. A live turn that cannot hear the
microphone live (``live_lost``) makes the next presses take the question whole until the pane
opens again.

The turn is the speech input seam's, so it works whether or not Voice Answer is switched on.
The speech provider is the Assistant's own choice for speech (its Model section), else Omnia's
default speech provider. Main thread only (Anki's recorder and live input are Qt objects).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening import TurnUpdate
from omnia.core.intelligence.speech.listening.pipelines.dictation import (
    IDLE,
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
        live: Decides whether a press is taken live (None: always whole).
        streamer: Builds the live provider (the Assistant's provider view).
        turn: The whole-recording turn; one on Anki's recorder by default (built on first use).
        live_turn: The live turn; one on the live input by default (built on first use).
    """

    def __init__(
        self,
        transcriber: Callable[[], Any],
        push: Callable[[str, dict[str, Any]], None],
        *,
        live: Optional[Any] = None,
        streamer: Optional[Callable[[], Any]] = None,
        turn: Optional[Any] = None,
        live_turn: Optional[Any] = None,
    ) -> None:
        self._transcriber = transcriber
        self._push = push
        self._live = live
        self._streamer = streamer
        self._turn = turn
        self._live_turn = live_turn
        self._active: Optional[Any] = None
        self._is_live = False
        self._reason = ""
        self._live_lost = False

    def press(self) -> dict[str, Any]:
        """The microphone was pressed: listen, or end the turn early."""
        if self._active is not None and self._active.phase != IDLE:
            self._active.press(self._on_update)
            return {"phase": self._active.phase}
        try:
            turn = self._choose()
        # Boundary: no recorder or live input on this platform is a message, not a crash.
        except Exception as exc:
            logger.warning("assistant: no microphone: %s", exc)
            return {"error": str(exc)}
        self._active = turn
        turn.press(self._on_update)
        return {"phase": turn.phase, "live": self._is_live}

    def stop(self) -> None:
        """Esc: a live turn ends and keeps what was said; a whole one is dropped."""
        if self._active is None or self._active.phase == IDLE:
            return
        if self._is_live:
            self._active.stop()
        else:
            self._active.cancel()

    def cancel(self) -> None:
        """Drop the turn in progress (the page going)."""
        for turn in (self._turn, self._live_turn):
            if turn is not None:
                turn.cancel()

    def _choose(self) -> Any:
        """The turn a press now takes: live where it can, else whole (and why not)."""
        decision = self._live.decision() if self._live is not None else None
        self._is_live = bool(decision and decision.live and not self._live_lost)
        self._reason = "" if self._is_live or decision is None else decision.reason
        if self._is_live:
            return self._live_dictation()
        return self._dictation()

    def _dictation(self) -> Any:
        if self._turn is None:
            from omnia.core.intelligence.speech.listening import DictationPipeline

            self._turn = DictationPipeline.in_anki(self._transcriber)
        return self._turn

    def _live_dictation(self) -> Any:
        if self._live_turn is None:
            from omnia.core.intelligence.speech.listening import (
                StreamingDictationPipeline,
            )

            live = self._live
            self._live_turn = StreamingDictationPipeline.in_anki(
                self._streamer or (lambda: None),
                self._transcriber,
                language=lambda: live.language if live is not None else "",
            )
        return self._live_turn

    def _on_update(self, update: TurnUpdate) -> None:
        if update.live_lost:
            self._live_lost = True
        self._push(
            "mic",
            {
                "phase": update.phase,
                "text": update.text,
                "done": update.done,
                "tentative": update.tentative,
                "live": self._is_live,
                "error": update.error,
                "note": update.note,
                "label": self._label(update.phase),
            },
        )

    def _label(self, phase: str) -> str:
        if phase == LISTENING and self._is_live:
            return t(
                "Listening live… ask your question; the words appear as you speak.",
                "Đang nghe trực tiếp… hãy nói câu hỏi; chữ hiện ra khi bạn nói.",
            )
        if phase == LISTENING and self._reason:
            return t(
                "Listening… ask your question; it is transcribed when you pause ({why}).",
                "Đang nghe… hãy nói câu hỏi; câu hỏi được chép lời khi bạn ngừng ({why}).",
                why=self._reason,
            )
        if phase == LISTENING:
            return t(
                "Listening… ask your question; it ends when you pause.",
                "Đang nghe… hãy nói câu hỏi; sẽ dừng khi bạn ngừng nói.",
            )
        if phase == RECORDING and self._is_live:
            return t(
                "Listening live… press the microphone or Esc when you are done.",
                "Đang nghe trực tiếp… nhấn micro hoặc Esc khi nói xong.",
            )
        if phase == RECORDING:
            return t(
                "Recording… press the microphone to stop.",
                "Đang ghi âm… nhấn micro để dừng.",
            )
        if phase == TRANSCRIBING and self._is_live:
            return t("Correcting the transcript…", "Đang sửa bản chép lời…")
        if phase == TRANSCRIBING:
            return t("Transcribing…", "Đang chép lời…")
        return ""
