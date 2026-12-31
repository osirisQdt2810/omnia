"""Translate reached from a clipper, by name through the core service seam (ADR-019)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional, cast

from omnia.core.components import services
from omnia.plugins.general.word_lookup.server.errors import (
    TranslateUnavailableError,
)

#: The name Translate publishes under. A literal rather than an import, as Phrase Check's is.
_TRANSLATE_SERVICE = "translate.translate"


class TranslateBridge:
    """Translates a clipper's selection through Translate, never importing it.

    Looked up by name on every request: while Translate is off its absence is an answer, and
    lookups are served all the same.
    """

    @property
    def available(self) -> bool:
        """Whether Translate is on now."""
        return self._published() is not None

    def translate(self, text: str, target: str, refresh: bool) -> dict[str, Any]:
        """Translate ``text`` into the language named ``target``.

        Raises:
            TranslateUnavailableError: When Translate is not running.
        """
        translate = self._published()
        if translate is None:
            raise TranslateUnavailableError(
                "Translate is switched off in Omnia — turn it on to translate a selection"
            )
        return dict(translate(text, target, refresh))

    @staticmethod
    def _published() -> Optional[Callable[[str, str, bool], dict[str, Any]]]:
        found = services.lookup(_TRANSLATE_SERVICE)
        if not callable(found):
            return None
        return cast("Callable[[str, str, bool], dict[str, Any]]", found)
