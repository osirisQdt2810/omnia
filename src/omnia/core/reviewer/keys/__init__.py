"""A feature's own keys in the reviewer: bound only when nothing holds them already, and one
that is taken is said once with the feature's name (:class:`~.binding.ReviewerKeys`).

``shortcut`` (pure) compares two key sequences as Qt reads them; ``binding`` adds the free ones
to Anki's reviewer list (``state_shortcuts_will_change``).
"""

from __future__ import annotations

from omnia.core.reviewer.keys.binding import ReviewerKey, ReviewerKeys
from omnia.core.reviewer.keys.shortcut import ReviewerShortcut, normalise_shortcut

__all__ = ["ReviewerKey", "ReviewerKeys", "ReviewerShortcut", "normalise_shortcut"]
