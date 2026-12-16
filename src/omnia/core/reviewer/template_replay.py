"""Anki's replay (R, F5, the menu) for a card whose template plays its own audio (ADR-102).

A field holding an HTML5 ``<audio>`` element gives Anki nothing to queue: the side has no av
tags, so ``Reviewer.replayAudio`` replays nothing, and Anki's R shortcut never reaches the
page (measured on 25.09: the key is Anki's, the page gets no ``keydown``). Anki still fires
``gui_hooks.audio_will_replay(webview, card, is_question)``; for a side with no av tags of its
own this calls the template's ``window.omniaReplay()`` when it defines one.

``window.omniaReplay`` is a TEMPLATE contract, like ``window.omniaCard``: append-only, never
renamed, and a template works without it (its ▶ buttons and its own ``r`` key handler stay).
The Previewer and Card Layout fire the same hook with their own webview, so it works there too.
Installed and removed with the web injector.
"""

from __future__ import annotations

from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat

#: The function a card template defines to replay its own audio (ADR-102). Never renamed.
REPLAY_FUNCTION = "omniaReplay"

logger = get_logger("reviewer")


class TemplateReplay:
    """Hands Anki's replay to the template's ``window.omniaReplay`` when Anki has nothing."""

    def __init__(self) -> None:
        self._installed = False

    def install(self) -> None:
        """Subscribe to ``audio_will_replay``. Idempotent."""
        if self._installed:
            return
        anki_compat.subscribe_hook("audio_will_replay", self._on_audio_will_replay)
        self._installed = True

    def uninstall(self) -> None:
        """Unsubscribe (safe when not installed)."""
        if not self._installed:
            return
        anki_compat.unsubscribe_hook("audio_will_replay", self._on_audio_will_replay)
        self._installed = False

    @staticmethod
    def script() -> str:
        """The statement that calls the template's replay, when it has one."""
        return (
            f'if (typeof window.{REPLAY_FUNCTION} === "function") '
            f"{{ window.{REPLAY_FUNCTION}(); }}"
        )

    @staticmethod
    def wanted(card: Any, is_question: bool) -> bool:
        """Whether the side has no av tags of its own (Anki's replay then plays nothing).

        A side with a real ``[sound:]`` is Anki's to replay; calling the template too would
        play twice.
        """
        if card is None:
            return False
        try:
            tags = card.question_av_tags() if is_question else card.answer_av_tags()
        except (AttributeError, TypeError):
            return False
        return not tags

    def _on_audio_will_replay(self, webview: Any, card: Any, is_question: bool) -> None:
        if webview is None or not self.wanted(card, is_question):
            return
        try:
            webview.eval(self.script())
        except RuntimeError:  # the webview is gone (closed window)
            logger.debug("reviewer: replay script not delivered; webview gone")
