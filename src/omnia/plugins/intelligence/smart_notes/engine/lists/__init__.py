"""Word lists a field generates, cleaned after the model wrote them.

Modules:

- ``sanitiser``: :class:`ListSanitiser`, which drops the head word, repeats and excluded words.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.lists.sanitiser import ListSanitiser

__all__ = ["ListSanitiser"]
