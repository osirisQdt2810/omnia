"""The clips the back of a card speaks for its items, found or made (:class:`AloudClips`).

* **The prompt** asking for an item (:class:`~.wording.ItemPrompt`): made once per wording and
  voice, at :data:`~.setup.PROMPT_SPEED`, and kept under the add-on's ``user_files``
  (``voice_answer/prompt-<hash>.<ext>``), never in the collection's media: these are Omnia's own
  words, not a note's.
* **An item's own sound**: the media file :class:`~.item_sound.ItemSound` names, in the
  collection's media folder so it syncs. Played when it is there; else, when the card makes
  missing sounds, spoken in the item's language and written under exactly that name first.

Both are spoken with Voice Answer's Sound model (its AI preset: a provider, its model and voice,
or the Auto-detect voice of the language; Omnia's default until one is picked). What to speak
with is read on the main thread; the speech is made off it (the bridge's ``run_in_background``)
and kept on the main thread. A clip asked for while it is being made waits for that one.
Whoever asks hears back on the main thread: the file, or None when there is none and none could
be made, which the back then skips.

No ``aqt``/``anki`` import: the provider hub and the media folder come through what is handed in.
"""

from __future__ import annotations

import contextlib
import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.item_sound import (
    ItemSound,
)
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.setup import (
    PROMPT_SPEED,
)

logger = get_logger("voice_answer")

#: The prompt is English, as the verdict clips are.
PROMPT_LANGUAGE = "en"
#: Where under ``user_files`` the prompts are kept (beside the verdict's pauses).
CACHE_FOLDER = "voice_answer"

#: What a caller hears back: the clip, or None.
Then = Callable[[Optional[Path]], None]


@dataclass(frozen=True)
class _Voice:
    """What one text is spoken with: the provider, its model and voice, and the language."""

    provider: str = ""
    model: str = ""
    mode: str = ""
    voice: str = ""
    language: str = ""
    speed: float = 1.0

    @classmethod
    def of(cls, hub: Any, language: str, speed: float) -> _Voice:
        """The feature's sound choice for ``language`` (main thread: it reads the settings)."""
        choice = hub.sound_choice()
        if not choice.auto_voice:
            # A chosen voice fixes the language; without one the model's own voice speaks it.
            own = "" if choice.voice else language
            return cls(
                choice.provider, choice.model, choice.mode, choice.voice, own, speed
            )
        provider, voice = "", ""
        # No Auto-detect voice for the language: Omnia's default voice speaks it.
        with contextlib.suppress(ProviderError):
            provider, voice = hub.resolve_auto_voice(language)
        return cls(provider, voice=voice, language=language, speed=speed)

    def speak(self, hub: Any, text: str) -> tuple[bytes, str]:
        """``text`` spoken, as ``(audio, extension)`` (any thread; slow)."""
        tts = hub.tts(
            provider=self.provider, voice=self.voice, model=self.model, mode=self.mode
        )
        audio = tts.synthesize(
            text,
            lang=self.language or None,
            voice=self.voice or None,
            speed=self.speed,
        )
        return audio, str(tts.audio_ext)


class AloudClips:
    """Finds and makes the prompt and the items' sounds.

    Args:
        providers: Returns Voice Answer's provider hub (``sound_choice``, ``tts``…).
        bridge: The reviewer bridge: ``run_in_background``, ``media_dir``, ``write_media``.
        user_files: The add-on's ``user_files``; the prompts are kept in its
            :data:`CACHE_FOLDER`.
    """

    def __init__(
        self, providers: Callable[[], Any], bridge: Any, user_files: Path
    ) -> None:
        self._providers = providers
        self._bridge = bridge
        self._cache = user_files / CACHE_FOLDER
        # What is being made, with whoever waits for it.
        self._waiting: dict[str, list[Then]] = {}

    def prompt(self, words: str, then: Then) -> None:
        """``then`` gets the clip saying ``words``: kept, or made first."""
        try:
            hub = self._providers()
            voice = _Voice.of(hub, PROMPT_LANGUAGE, PROMPT_SPEED)
        # Boundary: a provider or setting that cannot be read costs the prompt, never the back.
        except Exception:
            logger.exception("voice_answer: could not choose the prompt's voice")
            then(None)
            return
        digest = hashlib.sha1(f"{words}\x1f{voice!r}".encode()).hexdigest()[:16]
        stem = f"prompt-{digest}"
        kept = sorted(self._cache.glob(f"{stem}.*")) if self._cache.is_dir() else []
        found = [path for path in kept if path.suffix != ".part"]
        if found:
            then(found[0])
            return

        def keep(audio: bytes, ext: str) -> Path:
            self._cache.mkdir(parents=True, exist_ok=True)
            path = self._cache / f"{stem}.{ext or 'mp3'}"
            partial = path.with_suffix(".part")
            partial.write_bytes(audio)
            partial.replace(path)
            return path

        self._make(stem, lambda: voice.speak(hub, words), keep, then)

    def item(self, item: str, language: str, make: bool, then: Then) -> None:
        """``then`` gets ``item``'s own sound: the media file, made first when it is missing
        and ``make`` is on (spoken in ``language``); None when there is none."""
        name = ItemSound(item).file_name
        try:
            folder = Path(self._bridge.media_dir()) if name else None
        # Boundary: a collection closing under the card has no media folder: no sound.
        except Exception:
            logger.exception("voice_answer: the media folder cannot be read")
            folder = None
        if folder is None:
            then(None)
            return
        if (folder / name).is_file():
            then(folder / name)
            return
        if not make:
            then(None)
            return
        try:
            hub = self._providers()
            voice = _Voice.of(hub, language or PROMPT_LANGUAGE, hub.tts_speed())
        # Boundary: a provider or setting that cannot be read costs the sound, never the back.
        except Exception:
            logger.exception("voice_answer: could not choose an item's voice")
            then(None)
            return

        def keep(audio: bytes, _ext: str) -> Path:
            # Exactly the item's name (Anki answers with the name it kept).
            # ponytail: a voice that speaks WAV (omnia-infer) is kept under the .mp3 name too;
            # Anki's player reads the content, not the name -- transcode once a phone cannot.
            return folder / str(self._bridge.write_media(name, audio))

        self._make(name, lambda: voice.speak(hub, item), keep, then)

    def _make(
        self,
        key: str,
        speak: Callable[[], tuple[bytes, str]],
        keep: Callable[[bytes, str], Path],
        then: Then,
    ) -> None:
        """Speak off the main thread, keep on it, and answer everyone waiting for ``key``."""
        waiting = self._waiting.get(key)
        if waiting is not None:
            waiting.append(then)
            return
        self._waiting[key] = [then]

        def answer(path: Optional[Path]) -> None:
            for each in self._waiting.pop(key, []):
                each(path)

        def made(spoken: tuple[bytes, str]) -> None:
            try:
                path: Optional[Path] = keep(*spoken)
            # Boundary: a clip that cannot be written is skipped, never a crash.
            except Exception:
                logger.exception("voice_answer: could not keep a spoken clip")
                path = None
            answer(path)

        def failed(exc: Exception) -> None:
            logger.warning("voice_answer: could not speak a clip: %s", exc)
            answer(None)

        self._bridge.run_in_background(speak, made, failed)
