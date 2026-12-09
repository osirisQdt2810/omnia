"""The Assistant pane's conversation history: what its History popover lists.

* :mod:`.listing` — :class:`HistoryListing`, the saved conversations as the popover's rows
  (title, how long ago, open, bookmarked).

Pure: stdlib and Omnia's i18n only.
"""

from __future__ import annotations

from omnia.gui.shell.assistant.history.listing import HistoryListing

__all__ = ["HistoryListing"]
