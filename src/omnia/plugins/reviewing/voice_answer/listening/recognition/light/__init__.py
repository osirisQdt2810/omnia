"""Bias recognition Light: the card's context, with the answer masked, is the prompt (pure).

- ``context_prompt``: :class:`ContextHint`, the level.
- ``context_fields``: :class:`ContextFields`, the card's Context fields as plain text (chosen,
  or Definition / Meaning / Example by name).
- ``masking``: :class:`AnswerMask`, the answer, its key phrases and their word forms as "…".

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition.light.context_fields import (
    ContextFields,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.light.context_prompt import (
    ContextHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.light.masking import (
    AnswerMask,
)

__all__ = ["AnswerMask", "ContextFields", "ContextHint"]
