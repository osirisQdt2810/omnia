"""What a deck picker's **Add deck…** asks Python for: the deck made, or why not.

A page's deck picker (``web/deck-picker.js``) never takes typed text as a deck setting: its
**Add deck…** asks for a name and the page posts it here. :class:`DeckCreator` checks the name
(a page is a trust boundary) and makes the deck through ``anki_compat``, so every page that
offers the picker (the settings window's forms, the Clippers page) answers the same way.

Pure until :meth:`DeckCreator.create` runs: the collection is reached only there, through the
``make`` callable (``anki_compat.create_deck`` by default; tests pass their own).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t

logger = get_logger()

#: The longest deck name taken from a page (Anki's own names are far shorter).
MAX_NAME = 200
#: Anki's deck path separator.
SEPARATOR = "::"


class DeckCreator:
    """Makes the deck a page's **Add deck…** names.

    Args:
        make: Makes a deck by its full name and returns the name as stored; the collection's
            own (``anki_compat.create_deck``) when not given.
    """

    def __init__(self, make: Optional[Callable[[str], str]] = None) -> None:
        self._make = make

    @staticmethod
    def clean(value: Any) -> str:
        """``value`` as a deck name (spaces around ``::`` dropped), or ``""`` when it is none."""
        if not isinstance(value, str) or len(value) > MAX_NAME:
            return ""
        parts = [part.strip() for part in value.split(SEPARATOR)]
        if not all(parts):
            return ""
        return SEPARATOR.join(parts)

    def create(self, data: Mapping[str, Any]) -> dict[str, Any]:
        """Answer one ``{"name"}`` request: ``{"name": stored name}`` or ``{"error": why}``."""
        name = self.clean(data.get("name"))
        if not name:
            return {
                "error": t(
                    "That is not a deck name: every part needs words.",
                    "Đó không phải là tên deck: mỗi phần đều cần có chữ.",
                )
            }
        try:
            return {"name": self._maker()(name)}
        # A UI boundary: the page says it, the log keeps the trace.
        except Exception as exc:
            logger.exception("settings: could not create the deck %r", name)
            return {
                "error": t(
                    "Could not create the deck: {error}",
                    "Không tạo được deck: {error}",
                    error=exc,
                )
            }

    def _maker(self) -> Callable[[str], str]:
        if self._make is not None:
            return self._make
        from omnia.core.system import anki_compat

        return anki_compat.create_deck
