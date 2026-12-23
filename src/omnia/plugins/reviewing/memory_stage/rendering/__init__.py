"""Memory Stages' rendering: the reviewer's card drawn from an in-memory copy of its template.

Modules:

- ``rewrite``: Pure: the template copy (fields swapped, a typing box added).
- ``masking``: Pure: the answer hidden in a swapped-in field's HTML.
- ``renderer``: Anki glue: the reviewer's render, swapped for the copy's (ADR-091); a trial
  render of the copy for the setup check.
- ``outcome``: Pure: what one render made (broken, a blank front, the answer still shown).
"""

from omnia.plugins.reviewing.memory_stage.rendering.masking import AnswerMask
from omnia.plugins.reviewing.memory_stage.rendering.outcome import RenderOutcome
from omnia.plugins.reviewing.memory_stage.rendering.renderer import CardRenderer
from omnia.plugins.reviewing.memory_stage.rendering.rewrite import (
    CLIP_FILTER,
    ITEM_FILTER,
    MASK_FILTER,
    FieldSwap,
    TemplateRewriter,
)

__all__ = [
    "CLIP_FILTER",
    "ITEM_FILTER",
    "MASK_FILTER",
    "AnswerMask",
    "CardRenderer",
    "FieldSwap",
    "RenderOutcome",
    "TemplateRewriter",
]
