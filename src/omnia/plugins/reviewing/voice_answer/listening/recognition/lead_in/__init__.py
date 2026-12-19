"""Bias recognition Lead-in: an example sentence cut right before the answer is the prompt (pure).

- ``lead_in_prompt``: :class:`LeadInHint`, the level.
- ``lead_in_fields``: :class:`LeadInFields`, the card's Lead-in fields as plain text (chosen, or
  Example / Sentence / Context by name; Prompt / Question for a sentence answer).
- ``cutting``: :class:`LeadInCut`, a sentence cut right before the answer's first occurrence.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition.lead_in.cutting import (
    LeadInCut,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.lead_in.lead_in_fields import (
    LeadInFields,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.lead_in.lead_in_prompt import (
    LeadInHint,
)

__all__ = ["LeadInCut", "LeadInFields", "LeadInHint"]
