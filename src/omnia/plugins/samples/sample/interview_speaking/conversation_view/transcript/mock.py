"""What 💬 shows on a mock interview's card: :class:`MockView`.

A Mock card is a timed scenario. Its panel is for grading oneself afterwards: the scenario, the
rubric as boxes to tick (one point each, counted, never saved), and the pushbacks: the notes of
its thread that are not mocks themselves (the deeper questions an interviewer asks next, each
with its model answer), then the follow-ups its FollowUps lists that no note answers. Another
mock in the same thread is another scenario, never a pushback.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadNote,
)


class MockView:
    """The scenario and rubric of one mock note, and which notes are its pushbacks.

    Args:
        mock: The mock interview's note.
    """

    def __init__(self, mock: ThreadNote) -> None:
        self._mock = mock

    def notes(self, thread: Sequence[ThreadNote]) -> list[ThreadNote]:
        """The notes its conversation is built from: itself and the thread's non-mocks."""
        mine = self._mock.note_id
        return [n for n in thread if n.note_id == mine or not n.mock]

    def payload(self) -> dict[str, Any]:
        """The scenario and the rubric, as the panel draws them above the pushbacks."""
        return {"scenario": self._mock.question, "rubric": list(self._mock.rubric)}
