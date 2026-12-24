"""A word's or phrase's sound: its file name in the collection's media folder
(:class:`WordSoundName`).

The media file ``_omnia_tts_<text>.mp3``; the leading ``_`` keeps Anki's Check Media from
counting it as unused. The name is one for all of Omnia: a word's spoken clip belongs to no note
type and no card, so everything that says the word finds the same file, and it syncs with the
collection's media. There is no setting for it.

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
#: What Anki drops from a media name.
_UNSAFE = re.compile(r'[\[\]<>:"/?*^\\|\x00-\x1f\x7f]')
#: A run of whitespace, as Python or a card's script counts it (U+FEFF is only a script's).
_SPACES = re.compile(r"[\s\ufeff]+")


@dataclass(frozen=True)
class WordSoundName:
    """The media file of one word's or phrase's sound.

    Attributes:
        text: The word or phrase as the card shows it ("Dũng cảm").
    """

    text: str

    @property
    def file_name(self) -> str:
        """``_omnia_tts_<text>.mp3`` (``""``: nothing of the text can be in a file name)."""
        # Whitespace first (a tab or a line break is a space), then what a name cannot hold.
        spaced = _SPACES.sub(" ", self.text.lower()).strip()
        slug = _UNSAFE.sub("", unicodedata.normalize("NFC", spaced).replace(" ", "_"))
        while slug and len(f"{PREFIX}{slug}{EXTENSION}".encode()) > MAX_NAME_BYTES:
            slug = slug[:-1]
        return f"{PREFIX}{slug}{EXTENSION}" if slug else ""
