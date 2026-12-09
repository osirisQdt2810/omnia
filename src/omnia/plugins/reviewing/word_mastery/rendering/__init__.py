"""Memory Stages' rendering: the reviewer's card drawn from an in-memory copy of its template.

Modules:

- ``rewrite``: Pure: the template copy (fields swapped, a typing box added).
- ``masking``: Pure: the answer hidden in a swapped-in field's HTML.
- ``renderer``: Anki glue: the reviewer's render, swapped for the copy's (ADR-091).
"""

from omnia.plugins.reviewing.word_mastery.rendering.masking import AnswerMask
from omnia.plugins.reviewing.word_mastery.rendering.renderer import CardRenderer
from omnia.plugins.reviewing.word_mastery.rendering.rewrite import (
    MASK_FILTER,
    FieldSwap,
    TemplateRewriter,
)

__all__ = ["MASK_FILTER", "AnswerMask", "CardRenderer", "FieldSwap", "TemplateRewriter"]
