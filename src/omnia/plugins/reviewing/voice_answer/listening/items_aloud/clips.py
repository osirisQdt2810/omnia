"""The clips the back of a card speaks for its items, found or made (:class:`AloudClips`).

* **The prompt** asking for an item (:class:`~.wording.ItemPrompt`): made once per wording and
  voice, at :data:`~.setup.PROMPT_SPEED`, and kept under the add-on's ``user_files``
  (``voice_answer/prompt-<hash>.<ext>``), never in the collection's media: these are Omnia's own
  words, not a note's.
* **An item's own sound**: the media file every word's sound is, found or made by
  :class:`~omnia.core.intelligence.speech.word_sound.WordSounds`. Played when it is there; else, when the card makes
  missing sounds, spoken in the item's language and written under exactly that name first.

Both are spoken with the note type's or card's own Sound model, else Voice Answer's (its AI preset: a provider, its model and voice,
or the Auto-detect voice of the language; Omnia's default until one is picked). What to speak
with is read on the main thread; the speech is made off it (the bridge's ``run_in_background``)
and kept on the main thread. A clip asked for while it is being made waits for that one.
Whoever asks hears back on the main thread: the file, or None when there is none and none could
be made, which the back then skips.

No ``aqt``/``anki`` import: the provider hub and the media folder come through what is handed in.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.intelligence.speech.word_sound import (
    ClipMaking,
    Then,
    Voice,
    WordSounds,
)
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.setup import (
    PROMPT_SPEED,
)

logger = get_logger("voice_answer")

#: The prompt is English, as the verdict clips are.
PROMPT_LANGUAGE = "en"
#: Where under ``user_files`` the prompts are kept (beside the verdict's pauses).
CACHE_FOLDER = "voice_answer"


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
        self._cache = user_files / CACHE_FOLDER
        self._making = ClipMaking(bridge)
        self._words = WordSounds(providers, bridge)

    def prompt(self, words: str, then: Then, own: Optional[AIChoice] = None) -> None:
        """``then`` gets the clip saying ``words``: kept, or made first (with the card's ``own``
        sound choice, when it has one)."""
        try:
            hub = self._providers()
            voice = Voice.of(hub, PROMPT_LANGUAGE, PROMPT_SPEED, own)
        # Boundary: a provider or setting that cannot be read costs the prompt, never the back.
        except Exception:
            logger.exception("voice_answer: could not choose the prompt's voice")
            then(None)
            return
        # The "_" keeps the names of the prompts already kept: the class was named with it.
        digest = hashlib.sha1(f"{words}\x1f_{voice!r}".encode()).hexdigest()[:16]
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

        self._making.make(stem, lambda: voice.speak(hub, words), keep, then)

    def item(
        self,
        item: str,
        language: str,
        make: bool,
        then: Then,
        own: Optional[AIChoice] = None,
    ) -> None:
        """``then`` gets ``item``'s own sound: the media file, made first when it is missing
        and ``make`` is on (spoken in ``language``, with the card's ``own`` sound choice when it
        has one); None when there is none."""
        self._words.get(item, language, then, make=make, own=own)
