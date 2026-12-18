"""The reviewer side of "Practise the whole conversation": :class:`PracticeRun`.

The panel asks each step in turn. For each it sends ``listen``; Voice Answer's spoken practice
(published by name while Voice Answer is on: :data:`VOICE`, ADR-019) listens on this
computer's microphone and transcribes, and every update is pushed back into the page
(``window.omniaThreadView.heard``). Then ``check`` says which of the step's key phrases were
said (Voice Answer's key-phrase check) and whether it started slowly. With Voice Answer off,
``listen`` says so and the panel lets the learner tick what they said; ``check`` then reads the
ticks. Auto Flip is held while a practice runs, so the card is not turned over or graded
under it. Nothing is graded and no card's schedule changes.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.reviewer.side import ANSWER
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadNote,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    PracticeTurn,
)

logger = get_logger("thread_view")

#: What Voice Answer publishes its spoken practice under, and Auto Flip its runtime.
VOICE = "voice_answer.practice"
AUTO_FLIP = "auto_flip.runtime"
#: The longest transcript, and the most ticks, a page may send.
_MAX_TEXT = 20_000
_MAX_TICKS = 50
#: Pushes one update into the page.
_HEARD = "window.omniaThreadView && window.omniaThreadView.heard({payload});"


class PracticeRun:
    """The practice handlers (see the module docstring).

    Args:
        read_note: The note of a step, read with its note type's fields, or None (gone).
    """

    def __init__(self, read_note: Callable[[int], Optional[ThreadNote]]) -> None:
        self._read_note = read_note

    def handlers(self) -> Mapping[str, Callable[[dict[str, Any], Any], Any]]:
        """The ops the panel sends, by name."""
        return {
            "listen": self.on_listen,
            "stop": self.on_stop,
            "cancel": self.on_cancel,
            "check": self.on_check,
        }

    @staticmethod
    def available() -> bool:
        """Voice Answer is on: steps can be answered aloud."""
        return callable(getattr(services.lookup(VOICE), "listen", None))

    def on_listen(self, _data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """Listen for one answer; ``{"voice": False}`` when Voice Answer is off."""
        voice = services.lookup(VOICE)
        if not callable(getattr(voice, "listen", None)):
            return {"voice": False}
        self._hold_auto_flip()
        voice.listen(self._push)  # type: ignore[union-attr]
        return {"voice": True}

    @staticmethod
    def on_stop(_data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """End the answer now: what was said is transcribed."""
        stop = getattr(services.lookup(VOICE), "stop", None)
        if callable(stop):
            stop()
        return {"ok": True}

    @classmethod
    def on_cancel(cls, _data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """The practice was closed: drop the answer in progress, let Auto Flip run again."""
        cls.cancel_any()
        return {"ok": True}

    def on_check(self, data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """How one step went: key phrases said and missed, and a slow start."""
        note_id = data.get("note")
        if isinstance(note_id, bool) or not isinstance(note_id, int):
            return {"ok": False}
        note = self._read_note(note_id)
        if note is None:
            return {"ok": False}
        start = data.get("startMs")
        start_ms = (
            start if isinstance(start, int) and not isinstance(start, bool) else 0
        )
        ticks = data.get("ticks")
        if isinstance(ticks, list):
            said = [t for t in ticks[:_MAX_TICKS] if isinstance(t, str)]
            turn = PracticeTurn.ticked(note.key_phrases, said, start_ms)
        else:
            text = data.get("text")
            heard = text[:_MAX_TEXT] if isinstance(text, str) else ""
            turn = PracticeTurn.checked(self._phrases(heard, note), start_ms)
        return {"ok": True, **turn.payload()}

    @classmethod
    def cancel_any(cls) -> None:
        """Drop a practice answer in progress (the panel closed, or the feature stopped)."""
        cancel = getattr(services.lookup(VOICE), "cancel", None)
        if callable(cancel):
            cancel()
        card = anki_compat.current_card()
        if card is not None:
            cls._auto_flip("release_answer", int(card.id))

    @staticmethod
    def _phrases(heard: str, note: ThreadNote) -> list[Any]:
        """Voice Answer's check of ``heard`` against the note's key phrases."""
        check = getattr(services.lookup(VOICE), "check", None)
        if not callable(check) or not note.key_phrases:
            return [{"phrase": p, "covered": False} for p in note.key_phrases]
        # Another feature's failure must not stop the practice: the phrases read as missed.
        try:
            return list(check(heard, note.answer, note.key_phrases))
        except Exception:
            logger.exception("thread_view: Voice Answer could not check the answer")
            return [{"phrase": p, "covered": False} for p in note.key_phrases]

    @staticmethod
    def _push(update: Mapping[str, Any]) -> None:
        anki_compat.reviewer_eval(_HEARD.format(payload=json.dumps(dict(update))))

    @classmethod
    def _hold_auto_flip(cls) -> None:
        """Keep Auto Flip from turning the card over, or grading it, during the practice."""
        card = anki_compat.current_card()
        if card is None:
            return
        side = anki_compat.reviewer_side()
        cls._auto_flip(
            "hold_answer" if side == ANSWER else "hold_question", int(card.id)
        )

    @staticmethod
    def _auto_flip(call: str, card_id: int) -> None:
        act = getattr(services.lookup(AUTO_FLIP), call, None)
        if not callable(act):
            return
        # Another plugin's failure must not stop the practice; its timer then simply runs.
        try:
            act(card_id)
        except Exception:
            logger.exception("thread_view: Auto Flip's %s failed", call)
