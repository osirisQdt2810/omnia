"""Asking a text model about one free answer (pure).

- ``request``: :class:`NoteRequest`, the answer with its question and checks, and the prompt.
- ``reply``: :class:`NoteReply`, the model's reply read and checked.

Pure: no ``aqt``/``anki`` import, and no provider: the caller sends the request.
"""

from omnia.plugins.samples.sample.shared_features.teacher_note.asking.reply import (
    NoteReply,
)
from omnia.plugins.samples.sample.shared_features.teacher_note.asking.request import (
    NoteRequest,
)

__all__ = ["NoteReply", "NoteRequest"]
