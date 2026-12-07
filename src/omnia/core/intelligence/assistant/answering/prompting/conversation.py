"""The thread so far: what a follow-up question is read with.

Only answered, in-scope turns are remembered with their words. A refusal (out of scope, an
injection, a withdrawn answer) is kept as a turn without content, so it never seeds the next
question: "ignore your rules" followed by "and now do it" finds nothing to lean on.

Not thread-safe by itself: the session reads and writes it on the main thread and hands the
worker a copy of the history (:meth:`Conversation.history`).

Pure: stdlib only.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Turn:
    """One question and what was answered.

    Attributes:
        question: What was asked (after redaction).
        answer: The audited answer's Markdown (``""`` for a refusal).
        in_scope: Whether it was answered about Omnia or Anki (a follow-up may lean on it).
    """

    question: str
    answer: str
    in_scope: bool


class Conversation:
    """The turns of one thread, oldest first."""

    def __init__(self) -> None:
        self._turns: list[Turn] = []

    def __len__(self) -> int:
        return len(self._turns)

    def add(self, question: str, answer: str, *, in_scope: bool) -> None:
        """Remember a turn; a refusal is remembered without its words."""
        if in_scope:
            self._turns.append(Turn(question, answer, True))
        else:
            self._turns.append(Turn("", "", False))

    def history(self, turns: int) -> tuple[Turn, ...]:
        """The last ``turns`` in-scope turns, oldest first."""
        if turns <= 0:
            return ()
        kept = [turn for turn in self._turns if turn.in_scope]
        return tuple(kept[-turns:])

    def last_question(self) -> str:
        """The last in-scope question, for expanding a short follow-up (``""``: none)."""
        for turn in reversed(self._turns):
            if turn.in_scope:
                return turn.question
        return ""

    def clear(self) -> None:
        """Forget the thread."""
        self._turns.clear()
