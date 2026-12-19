"""What the panel shows of a conversation for the card on screen: :class:`PanelView`.

The whole transcript by default, Q1 → A1 → Q2 → A2 …, every follow-up with it, each step with
its status dot, its R, its hiring bar and its topic chips; a step Study Path still holds is
dimmed with a 🔒 and why, its answer still shown. Behind "Show the rest" wait only:

* this card's own answer on the QUESTION side (its part of a split answer, or the whole step);
* later parts of its split answer, and later steps, when "Show what comes after this card" is
  off;
* the answers of steps not studied yet (new, or held by Study Path), when "Hide answers of
  steps I haven't reached" is on (never this card's own step).

A card whose note is in no listed step (a practice variant, a note without a step tag)
practises the whole conversation: every answer counts as its own.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.core.reviewer.side import ANSWER
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadNote,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript.progress import (
    NoteProgress,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript.steps import (
    Answer,
    Conversation,
    Step,
)

_TURN = Text("Turn {step}", "Lượt {step}")


@dataclass(frozen=True)
class PanelOptions:
    """What the learner set about what waits behind "Show the rest".

    Attributes:
        show_later: Later parts and steps are shown at once.
        hide_unreached: The answers of steps not studied yet wait.
    """

    show_later: bool = True
    hide_unreached: bool = False


class PanelView:
    """The steps the panel draws for one card, JSON-ready.

    Args:
        conversation: The conversation the card belongs to.
        current: The card's note.
        side: The side on screen (an unknown one reads as the question side).
        progress: Each note's progress, by note id (a note missing counts as new).
        options: What waits behind "Show the rest".
    """

    def __init__(
        self,
        conversation: Conversation,
        current: ThreadNote,
        side: str,
        progress: Mapping[int, NoteProgress],
        options: PanelOptions,
    ) -> None:
        self._steps = conversation.steps
        self._current = current
        self._on_question = side != ANSWER
        self._progress = progress
        self._options = options
        self._here = self._current_index()

    def steps(self) -> list[dict[str, Any]]:
        """Each step as the panel draws it, in order."""
        return [self._step(index, step) for index, step in enumerate(self._steps)]

    def _current_index(self) -> Optional[int]:
        """The card's step: the one of its step tag, else the one listing its note."""
        current = self._current
        for index, step in enumerate(self._steps):
            if current.step is not None and step.tag == current.step:
                return index
        return next(
            (i for i, step in enumerate(self._steps) if step.holds(current.note_id)),
            None,
        )

    def _step(self, index: int, step: Step) -> dict[str, Any]:
        progress = NoteProgress.of_step(step.note_ids, self._progress)
        later = self._here is not None and index > self._here
        return {
            "title": tr(_TURN.format(step=index + 1)),
            "current": index == self._here,
            "hidden": later and not self._options.show_later,
            "questions": list(step.questions),
            "parts": [
                {"text": a.text, "hidden": self._hides(index, step, a, progress)}
                for a in step.answers
            ],
            "answered": step.answered,
            "keyPhrases": list(step.key_phrases),
            "noteId": step.note_ids[0] if step.note_ids else 0,
            "progress": progress.payload() if step.note_ids else None,
            "bar": step.bar.payload() if step.bar else None,
        }

    def _hides(
        self, index: int, step: Step, answer: Answer, progress: NoteProgress
    ) -> bool:
        """Whether ``answer`` of the step at ``index`` waits behind the toggle."""
        here, current = self._here, self._current
        if here is None:
            return self._on_question  # the card practises the whole conversation
        if index == here:
            if current.part is None or current.part not in step.parts:
                return self._on_question
            if answer.part == current.part:
                return self._on_question
            if answer.part > current.part:
                return not self._options.show_later
            return False
        if self._options.hide_unreached and progress.unreached:
            return True
        return index > here and not self._options.show_later
