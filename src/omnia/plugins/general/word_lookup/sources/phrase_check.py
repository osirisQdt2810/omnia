"""Phrase Check reached from a clipper, by name through the core service seam (ADR-019)."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.plugins.general.word_lookup.server.errors import (
    PhraseCheckUnavailableError,
)

if TYPE_CHECKING:
    from omnia.plugins.general.word_lookup.server import LookupService

#: The name phrase_check publishes its corrector under. A literal rather than an import: this
#: plugin must load and serve lookups in a build where phrase_check does not exist at all.
_CHECK_SERVICE = "phrase_check.check"

_SAVE_SERVICE = "phrase_check.save"


class PhraseCheckBridge:
    """Corrects and saves a clipper's phrase through phrase_check, never importing it.

    Two plugins that import each other cannot be switched off independently, and word_lookup
    must keep serving lookups while Phrase Check is off: so the corrector is looked up by name on
    every request, and its absence is an answer.
    """

    def __init__(self, service: Callable[[], Optional[LookupService]]) -> None:
        """Args:
        service: The running lookup service, whose main-thread hop a save hands on; ``None``
            when it is not running (tests and headless runs, where the write happens inline).
        """
        self._service = service

    def check(self, text: str, mode: str, refresh: bool) -> dict[str, Any]:
        """Correct a phrase through phrase_check, found by NAME through the core seam.

        Never imported: two plugins that import each other cannot be switched off independently,
        and this one must keep serving lookups when Phrase Check is off (ADR-019).

        Raises:
            PhraseCheckUnavailableError: When Phrase Check is not running.
        """
        from omnia.core.components import services

        checker = services.lookup(_CHECK_SERVICE)
        if not callable(checker):
            raise PhraseCheckUnavailableError(
                "Phrase Check is switched off in Omnia — turn it on to correct a phrase"
            )
        return dict(checker(text, mode, refresh))

    def save(
        self, text: str, mode: str, *, deck: str = "", note_type: str = ""
    ) -> dict[str, Any]:
        """Save a checked phrase as a note, through phrase_check, in ``deck`` as ``note_type``.

        Found by NAME through the core seam, like :meth:`check` (ADR-019). An empty ``deck`` or
        ``note_type`` is phrase_check's own setting.

        Runs on the HTTP WORKER thread, and must: the first thing a save does is resolve the
        correction, which on a cache miss is a synchronous call to an LLM. What is handed over
        is the marshaller, so phrase_check can put the COLLECTION work — and only that — on the
        Qt main thread. One implementation of "hop and wait" is the point; a second copy would
        be a second timeout policy to keep in step with this one.

        Raises:
            PhraseCheckUnavailableError: When Phrase Check is not running.
        """
        from omnia.core.components import services

        save = services.lookup(_SAVE_SERVICE)
        if not callable(save):
            raise PhraseCheckUnavailableError(
                "Phrase Check is switched off in Omnia — turn it on to save a correction"
            )
        service = self._service()
        # None in tests and headless runs: there is no Qt loop to marshal onto, so the write
        # happens inline, which is where it already was.
        on_main = service.call_on_main if service is not None else None
        return dict(save(text, mode, None, on_main, deck=deck, note_type=note_type))
