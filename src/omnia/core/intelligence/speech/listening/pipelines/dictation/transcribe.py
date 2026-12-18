"""A dictated turn's recording → its text, off the main thread (no ``aqt`` import).

The speech provider is built per turn by the caller's transcriber (its own model choice, else
Omnia's default), so a settings change applies to the next turn. The first use of a local model
downloads it, under a progress window that says so; the text comes back with its whitespace
folded.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from omnia.core.language.i18n import t

_SPACES = re.compile(r"\s+")


class Transcription:
    """Transcribes one recording at a time.

    Args:
        transcriber: Builds the speech-to-text provider.
        background: ``(op, on_done, on_failed, label)``: runs ``op`` off the main thread and
            its result back on it.
        language: The language the turn is spoken in, or ``""`` to let the provider detect it.
    """

    def __init__(
        self,
        transcriber: Callable[[], Any],
        background: Callable[..., None],
        language: Callable[[], str] = lambda: "",
    ) -> None:
        self._transcriber = transcriber
        self._background = background
        self._language = language

    def start(
        self,
        data: bytes,
        on_text: Callable[[str], None],
        on_failed: Callable[[Exception], None],
    ) -> None:
        """Transcribe the WAV ``data``; ``on_text(text)`` or ``on_failed(exc)`` follows.

        Raises:
            Exception: The provider could not be built (an unknown provider, a config that
                cannot build it); nothing runs then.
        """
        provider = self._transcriber()
        pending = provider.pending_download()
        label = None
        if pending:
            label = t(
                "Downloading {what} — first use only, then everything is offline…",
                "Đang tải {what} — chỉ lần đầu, sau đó mọi thứ chạy không cần mạng…",
                what=pending,
            )
        language = self._language()
        self._background(
            lambda: provider.transcribe(data, mime="audio/wav", language=language),
            lambda transcript: on_text(self.text_of(transcript)),
            on_failed,
            label,
        )

    @staticmethod
    def text_of(transcript: Any) -> str:
        """A transcript's text, its whitespace folded (``""``: nothing was said)."""
        return _SPACES.sub(" ", str(getattr(transcript, "text", "") or "")).strip()
