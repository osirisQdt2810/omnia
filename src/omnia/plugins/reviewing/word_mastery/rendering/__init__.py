"""Memory Stages' rendering: the reviewer's card drawn from an in-memory copy of its template.

Modules:

- ``rewrite``: Pure: the template copy (fields swapped, a typing box added).
- ``masking``: Pure: the answer hidden in a swapped-in field's HTML.
- ``renderer``: Anki glue: the reviewer's render, swapped for the copy's (ADR-091), and a
  sample note's front rendered the same way for the settings page's preview.
- ``static_front``: Pure: that front made safe and static (nothing runs or plays).
"""

from omnia.plugins.reviewing.word_mastery.rendering.masking import AnswerMask
from omnia.plugins.reviewing.word_mastery.rendering.renderer import CardRenderer
from omnia.plugins.reviewing.word_mastery.rendering.rewrite import (
    MASK_FILTER,
    FieldSwap,
    TemplateRewriter,
)
from omnia.plugins.reviewing.word_mastery.rendering.static_front import StaticFront

__all__ = [
    "MASK_FILTER",
    "AnswerMask",
    "CardRenderer",
    "FieldSwap",
    "StaticFront",
    "TemplateRewriter",
]
