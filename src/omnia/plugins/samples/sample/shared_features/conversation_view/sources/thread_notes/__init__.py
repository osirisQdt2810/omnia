"""Conversations written as multi-note chains tagged ``thread::<id>`` (:class:`ThreadNotesSource`).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.plugins.samples.sample.shared_features.conversation_view.sources.thread_notes.chain import (
    ThreadNotesSource,
)

__all__ = ["ThreadNotesSource"]
