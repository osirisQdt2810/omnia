"""Where a conversation comes from: one interface, one subpackage per way of writing it.

Pure: no ``aqt``/``anki`` import anywhere in this package.

- ``source``: :class:`ConversationSource`, the interface.
- ``listed``: :class:`ListedFollowUps`, follow-ups a note lists that no note answers (shared).
- ``picker``: :class:`SourcePicker`, which source owns the card's note.
- ``thread_notes``: :class:`ThreadNotesSource`, multi-note chains tagged ``thread::<id>``.
- ``follow_ups``: :class:`FollowUpsSource`, one note and the questions its FollowUps lists.
"""

from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources.follow_ups import (
    FollowUpsSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources.listed import (
    ListedFollowUps,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources.picker import (
    SourcePicker,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources.source import (
    ConversationSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources.thread_notes import (
    ThreadNotesSource,
)

__all__ = [
    "ConversationSource",
    "FollowUpsSource",
    "ListedFollowUps",
    "SourcePicker",
    "ThreadNotesSource",
]
