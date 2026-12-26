"""A word's or phrase's sound: its file name in the collection's media folder
(:class:`WordSoundName`).

The media file ``_omnia_tts_<text>.mp3``; the leading ``_`` keeps Anki's Check Media from
counting it as unused. The name is one for all of Omnia: a word's spoken clip belongs to no note
type and no card, so everything that says the word finds the same file, and it syncs with the
collection's media. There is no setting for it. Only a note type or card that chose a voice of its
own has a file of its own, ``_omnia_tts_<text>@<voice>.mp3`` (:meth:`~.voice.Voice.mark`): another voice's sound is not its.

The text becomes the name's middle as Anki would store it: Unicode NFC, lowercase, each run of
whitespace one ``_``, and each character Anki drops from a media name dropped too (``[ ] < > :
" / ? * ^ \\ |`` and control characters), so letters with diacritics stay ("Dũng cảm" →
``_omnia_tts_dũng_cảm.mp3``) and the file is written under exactly that name. A name longer than
Anki keeps (:data:`MAX_NAME_BYTES`) is cut at the end of the text. A text with nothing left has
no sound.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

#: The start of every word's sound, Omnia-wide.
PREFIX = "_omnia_tts_"
#: The sound's extension, whatever the voice that made it.
EXTENSION = ".mp3"
#: The longest media name Anki keeps, in UTF-8 bytes (it cuts a longer one).
MAX_NAME_BYTES = 120
#: How much of a voice's name a file name keeps (its end tells voices apart).
MAX_VOICE_LETTERS = 40
#: What Anki drops from a media name.
_UNSAFE = re.compile(r'[\[\]<>:"/?*^\\|\x00-\x1f\x7f]')
#: A run of whitespace, as Python or a card's script counts it (U+FEFF is only a script's).
_SPACES = re.compile(r"[\s\ufeff]+")


@dataclass(frozen=True)
class WordSoundName:
    """The media file of one word's or phrase's sound.

    Attributes:
        text: The word or phrase as the card shows it ("Dũng cảm").
        voice: The mark of the voice a note type or card chose for itself; ``""``: the one sound all of
            Omnia shares.
    """

    text: str
    voice: str = ""

    @property
    def file_name(self) -> str:
        """``_omnia_tts_<text>.mp3``, or ``_omnia_tts_<text>@<voice>.mp3`` for a voice of its own
        (``""``: nothing of the text can be in a file name)."""
        # Whitespace first (a tab or a line break is a space), then what a name cannot hold.
        slug = self._slug(self.text)
        voice = self._slug(self.voice)[-MAX_VOICE_LETTERS:]
        end = f"@{voice}{EXTENSION}" if voice else EXTENSION
        while slug and len(f"{PREFIX}{slug}{end}".encode()) > MAX_NAME_BYTES:
            slug = slug[:-1]
        return f"{PREFIX}{slug}{end}" if slug else ""

    @staticmethod
    def _slug(text: str) -> str:
        """``text`` as a part of a media name."""
        spaced = _SPACES.sub(" ", text.lower()).strip()
        return _UNSAFE.sub("", unicodedata.normalize("NFC", spaced).replace(" ", "_"))
