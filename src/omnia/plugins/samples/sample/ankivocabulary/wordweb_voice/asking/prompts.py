"""What is said before each blank: :class:`PromptClips` (pure).

The synonym's and the opposite's prompts are short clips bundled with the AnkiVocabulary sample
(``samples/ankivocabulary/prompts/``), made once with Omnia's Edge TTS (``en-US-AriaNeural``,
silence trimmed): ``synonym-<letter>.mp3`` says "Synonym, starts with S", ``opposite-<letter>``
"Opposite, starts with O"; a letter with an accent is said as its plain letter (``é`` as ``e``),
and one with no plain letter (``ø``) is asked with no prompt. The word family plays the note's own sentence with a beep at the gap
(its field, made by Smart Notes), else the bundled "Word family: fill the gap".

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking.blank import (
    FAMILY,
    OPPOSITE,
    SYNONYM,
    Blank,
)

#: The bundled clips' folder, inside the sample's.
FOLDER = Path("ankivocabulary") / "prompts"
#: Each kind's clip, by its first letter.
_NAMES = {SYNONYM: "synonym-{letter}.mp3", OPPOSITE: "opposite-{letter}.mp3"}
#: The word family's clip when the note has no sentence audio.
FAMILY_CLIP = "word-family.mp3"
#: The audio file a field holds: an HTML5 player's ``src``, or a ``[sound:]`` tag.
_AUDIO = re.compile(r"""\bsrc\s*=\s*["']([^"']+)["']|\[sound:([^\]]+)\]""", re.I)


class PromptClips:
    """Finds the clips said before each blank.

    Args:
        folder: Where the bundled clips are.
    """

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    @property
    def folder(self) -> Path:
        """Where the bundled clips are."""
        return self._folder

    @classmethod
    def bundled(cls) -> PromptClips:
        """The clips shipped with the AnkiVocabulary sample."""
        return cls(SampleCatalog.default_root() / FOLDER)

    def for_blank(
        self, blank: Blank, *, say: bool, family_field: str, media: Path
    ) -> tuple[str, ...]:
        """The files said before ``blank`` (absolute paths; none when nothing is).

        Args:
            blank: The blank.
            say: "Say what each blank asks" is on (the word family's sentence is played
                whatever it says: it IS that blank's question).
            family_field: The value of the note's word family sentence audio field.
            media: The collection's media folder.
        """
        if blank.kind == FAMILY:
            own = self.audio_file(family_field)
            path = media / own if own else None
            if path is not None and path.is_file():
                return (str(path),)
            return self._bundled(FAMILY_CLIP)
        name = _NAMES.get(blank.kind)
        letter = self.plain_letter(blank.letter)
        if not say or name is None or not letter:
            return ()
        return self._bundled(name.format(letter=letter))

    @staticmethod
    def plain_letter(letter: str) -> str:
        """``letter`` without its accent (``é`` → ``e``): the clips cover a–z only; ``""`` for
        a letter that has no plain form."""
        plain = unicodedata.normalize("NFKD", letter).encode("ascii", "ignore").decode()
        return plain if len(plain) == 1 and plain.isalpha() else ""

    @staticmethod
    def audio_file(value: str) -> str:
        """The audio file name ``value`` (a field) holds, or ``""``."""
        match = _AUDIO.search(value or "")
        if match is None:
            return ""
        name = (match.group(1) or match.group(2) or "").strip()
        # A file in the media folder only: a path or a URL is not one of the note's files.
        return "" if "/" in name or "\\" in name or ":" in name else name

    def _bundled(self, name: str) -> tuple[str, ...]:
        path = self._folder / name
        return (str(path),) if path.is_file() else ()
