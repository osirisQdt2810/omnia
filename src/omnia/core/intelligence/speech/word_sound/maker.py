"""A word's or phrase's sound, found in the media folder or made (:class:`WordSounds`).

The file is the one :class:`~.name.WordSoundName` names, in the collection's media folder so it
syncs. A missing one is spoken with the caller's sound choice (:class:`~.voice.Voice`) off the
main thread and written under exactly that name on it. The file is one for all of Omnia, so its
making is too: whichever feature asks for it while it is being made waits for that one.

Pure: no ``aqt``/``anki`` imports (the provider hub and the media folder are handed in).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.intelligence.speech.word_sound.making import ClipMaking, Then
from omnia.core.intelligence.speech.word_sound.name import WordSoundName
from omnia.core.intelligence.speech.word_sound.voice import Voice

logger = get_logger("word_sound")

#: What a text whose language is not known is spoken in.
DEFAULT_LANGUAGE = "en"


class WordSounds:
    """Finds and makes the sounds of words and phrases (main thread).

    Args:
        providers: Returns the caller's provider hub (``sound_choice``, ``tts``…).
        bridge: The caller's way to Anki: ``run_in_background``, ``media_dir``,
            ``write_media``.
    """

    #: The files being made, by path, for every instance (main thread only).
    _being_made: ClassVar[dict[str, list[Then]]] = {}

    def __init__(self, providers: Callable[[], Any], bridge: Any) -> None:
        self._providers = providers
        self._bridge = bridge
        self._making = ClipMaking(bridge, self._being_made)

    def find(self, text: str) -> Optional[Path]:
        """The sound of ``text`` when it is in the media folder, else None."""
        path = self._path(text, None)
        return path if path is not None and path.is_file() else None

    def get(
        self,
        text: str,
        language: str,
        then: Then,
        *,
        make: bool = True,
        own: Optional[AIChoice] = None,
    ) -> None:
        """``then`` gets the sound of ``text``: found, or made first when it is missing and
        ``make`` is on (spoken in ``language``); None when there is none. ``own``: the sound
        choice of the note type or card asking, whose voice has a file of its own."""
        path = self._path(text, own)
        if path is None:
            then(None)
            return
        if path.is_file():
            then(path)
            return
        if not make:
            then(None)
            return
        try:
            hub = self._providers()
            voice = Voice.of(hub, language or DEFAULT_LANGUAGE, hub.tts_speed(), own)
        # Boundary: a provider or setting that cannot be read costs the sound, never the card.
        except Exception:
            logger.exception("word sound: could not choose a voice")
            then(None)
            return

        def keep(audio: bytes, _ext: str) -> Path:
            # One that came meanwhile (a sync) is the sound: Anki would rename a second one.
            if path.is_file():
                return path
            # Exactly the text's name (Anki answers with the name it kept).
            # ponytail: a voice that speaks WAV (omnia-infer) is kept under the .mp3 name too;
            # Anki's player reads the content, not the name -- transcode once a phone cannot.
            return path.parent / str(self._bridge.write_media(path.name, audio))

        self._making.make(str(path), lambda: voice.speak(hub, text), keep, then)

    def _path(self, text: str, own: Optional[AIChoice]) -> Optional[Path]:
        """Where the sound of ``text`` in ``own``'s voice is kept; None when it can have none."""
        # Auto-detect speaks as everything else does: the shared file is its sound too.
        voice = "" if own is None or own.auto_voice else own.voice or own.model
        name = WordSoundName(text, voice).file_name
        if not name:
            return None
        try:
            return Path(self._bridge.media_dir()) / name
        # Boundary: a collection closing under the card has no media folder: no sound.
        except Exception:
            logger.exception("word sound: the media folder cannot be read")
            return None
