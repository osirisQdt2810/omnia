"""The interface every way of writing a conversation implements: :class:`ConversationSource`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Optional

from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadNote,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    Conversation,
)


class ConversationSource(ABC):
    """One way a collection writes an interview conversation.

    The reviewer asks each source in turn whether it owns the card's note
    (:meth:`owns`), reads the notes of the thread it names (:meth:`thread`; the note alone
    when it names none) and hands them back to be put in order (:meth:`conversation`). Notes
    are gathered by tag or by note, never by deck: the steps of one conversation may sit in
    different decks.
    """

    @abstractmethod
    def owns(self, note: ThreadNote) -> bool:
        """Whether ``note``'s conversation is written this way."""

    def thread(self, note: ThreadNote) -> Optional[str]:
        """The thread whose notes make ``note``'s conversation; None: ``note`` alone."""
        return None

    @abstractmethod
    def conversation(
        self, current: ThreadNote, notes: Sequence[ThreadNote]
    ) -> Conversation:
        """``current``'s conversation, from ``notes`` (the thread's, or ``current`` alone)."""
