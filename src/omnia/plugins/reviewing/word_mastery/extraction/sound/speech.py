"""Speaking an item with no clip of its own, once, into the media folder (:class:`ItemSpeech`).

Reaches Anki only through :mod:`omnia.core.system.anki_compat`, lazily. The item is spoken in
the Auto-detect voice of its language (English or Vietnamese, guessed from its words), else the
default TTS voice, off the main thread; the clip is written to the media folder under
:meth:`~.fallback.SoundFallback.stem`. A card renders both sides at once, so a clip not yet
spoken when the card was drawn is played when the answer shows, as soon as it is ready.
"""

from __future__ import annotations

import contextlib
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.notes.language_guess import LanguageGuess
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.extraction.sound.fallback import (
    SoundFallback,
)

logger = get_logger("word_mastery")


class ItemSpeech:
    """Spoken items in the media folder: found, made, played.

    Args:
        providers: Returns the provider hub (``resolve_auto_voice``, ``tts``).
    """

    def __init__(self, providers: Callable[[], Any]) -> None:
        self._providers = providers
        self._pending: set[str] = set()
        self._lock = threading.Lock()

    def cached(self, text: str) -> str:
        """The media file of ``text`` spoken, when it was made already; ``""`` otherwise."""
        stem = SoundFallback.stem(text, LanguageGuess.of(text))
        try:
            folder = Path(anki_compat.media_dir())
        # The collection may be closing: nothing is cached then.
        except Exception:
            return ""
        found = sorted(folder.glob(f"{stem}.*"))
        return found[0].name if found else ""

    def prepare(self, text: str, then: Optional[Callable[[str], None]] = None) -> None:
        """Speak ``text`` into the media folder off the main thread (once at a time).

        ``then`` gets the file name on the main thread once it is written.
        """
        if not text or self.cached(text):
            return
        with self._lock:
            if text in self._pending:
                return
            self._pending.add(text)

        def done(name: str) -> None:
            with self._lock:
                self._pending.discard(text)
            if name and then is not None:
                then(name)

        def failed(exc: Exception) -> None:
            with self._lock:
                self._pending.discard(text)
            logger.warning("word_mastery: could not speak an item: %s", exc)

        # Network-bound: off the collection thread; the one media write is marshalled to the
        # main thread (``add_media_file``).
        anki_compat.run_in_background(
            lambda: self._speak(text),
            on_success=done,
            on_failure=failed,
            uses_collection=False,
        )

    def play(self, name: str) -> None:
        """Play media file ``name`` now."""
        anki_compat.replay_audio_file(str(Path(anki_compat.media_dir()) / name))

    def _speak(self, text: str) -> str:
        """Synthesise ``text`` and write it to the media folder (any thread)."""
        language = LanguageGuess.of(text)
        hub = self._providers()
        provider, voice = "", ""
        # No Auto-detect voice for the language: the default voice speaks it.
        with contextlib.suppress(ProviderError):
            provider, voice = hub.resolve_auto_voice(language)
        tts = hub.tts(provider=provider, voice=voice)
        audio = tts.synthesize(text, lang=language, voice=voice or None)
        name = f"{SoundFallback.stem(text, language)}.{tts.audio_ext}"
        return anki_compat.add_media_file(name, audio)
