"""Which source writes the card's conversation: :class:`SourcePicker`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional

from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources.follow_ups import (
    FollowUpsSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources.source import (
    ConversationSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources.thread_notes import (
    ThreadNotesSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadNote,
)


class SourcePicker:
    """Asks each source in turn: a thread first (the main path), then a note's own list.

    Args:
        sources: The sources, in the order they are asked.
    """

    def __init__(self, sources: Sequence[ConversationSource] = ()) -> None:
        self._sources = tuple(sources) or (ThreadNotesSource(), FollowUpsSource())

    def for_note(self, note: ThreadNote) -> Optional[ConversationSource]:
        """The first source that owns ``note``'s conversation, or None: it has none."""
        return next((s for s in self._sources if s.owns(note)), None)
