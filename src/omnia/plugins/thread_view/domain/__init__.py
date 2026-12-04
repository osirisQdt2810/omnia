"""Conversation View's domain: interview threads read from tags and ordered into turns.

Pure — no ``aqt``/``anki`` import — so every rule here tests headless:

* :class:`ThreadSpec` — the tag prefixes and field names; reads a note into a :class:`ThreadNote`.
* :class:`Conversation` — a thread's :class:`Turn` s in order, and the panel payload that marks
  the current turn and what stays hidden on this side of this card.
* :class:`ThreadButton` — the button of one card, with every word of the panel (:data:`LABELS`).
* :class:`LoadRequest` — the panel's ``load`` message, validated.
"""

from __future__ import annotations

from omnia.plugins.thread_view.domain.conversation import (
    ANSWER,
    QUESTION,
    SIDES,
    Conversation,
    Part,
    Turn,
)
from omnia.plugins.thread_view.domain.load_request import LoadRequest
from omnia.plugins.thread_view.domain.thread_button import (
    DEFAULT_POSITION,
    LABELS,
    ThreadButton,
)
from omnia.plugins.thread_view.domain.thread_spec import (
    DEFAULT_ANSWER_FIELD,
    DEFAULT_FALLBACK_FIELD,
    DEFAULT_PART_PREFIX,
    DEFAULT_QUESTION_FIELD,
    DEFAULT_STEP_PREFIX,
    DEFAULT_THREAD_PREFIX,
    ThreadNote,
    ThreadSpec,
)

__all__ = [
    "ANSWER",
    "DEFAULT_ANSWER_FIELD",
    "DEFAULT_FALLBACK_FIELD",
    "DEFAULT_PART_PREFIX",
    "DEFAULT_POSITION",
    "DEFAULT_QUESTION_FIELD",
    "DEFAULT_STEP_PREFIX",
    "DEFAULT_THREAD_PREFIX",
    "LABELS",
    "QUESTION",
    "SIDES",
    "Conversation",
    "LoadRequest",
    "Part",
    "ThreadButton",
    "ThreadNote",
    "ThreadSpec",
    "Turn",
]
