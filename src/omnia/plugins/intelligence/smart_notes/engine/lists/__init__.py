"""Word lists a field generates: read with one parser, cleaned after the model wrote them.

Modules:

- ``relations``: :class:`RelationList`, a synonym / antonym list read into its items
  (word, IPA, Vietnamese gloss, explanation).
- ``sanitiser``: :class:`ListSanitiser`, which drops the head word, repeats, excluded words and
  placeholders, and keeps at most 5 items.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.lists.relations import (
    RelationItem,
    RelationList,
)
from omnia.plugins.intelligence.smart_notes.engine.lists.sanitiser import ListSanitiser

__all__ = ["ListSanitiser", "RelationItem", "RelationList"]
