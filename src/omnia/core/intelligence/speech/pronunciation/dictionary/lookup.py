"""An English word's sounds, from the CMU Pronouncing Dictionary (pure).

The file is text, one word per line in byte order: ``word sounds sounds…``, each pronunciation in
broad IPA with **one character per sound** (``ʧ`` and ``ʤ`` as one letter; the diphthongs ``A`` as
in *day*, ``I`` *my*, ``O`` *go*, ``W`` *now*, ``Y`` *boy*), a stressed vowel followed by ``!``
(primary) or ``,`` (secondary). Two pronunciations are compared letter by letter without the stress
(:meth:`PronouncingDictionary.pronunciations`); :meth:`PronouncingDictionary.ipa` writes one as a
learner's dictionary prints it. A contraction is listed with its apostrophe. The file is unpacked once, at the first lookup, and kept as bytes that are
searched by halves: a dict of its 120,000 words would take ten times the memory and most of the
loading time.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import gzip
from functools import cached_property
from pathlib import Path

from omnia.core.intelligence.speech.pronunciation.dictionary.notation import (
    PrintedIpa,
)

DATA = Path(__file__).with_name("cmudict.txt.gz")


class PronouncingDictionary:
    """Looks a word's pronunciations up.

    Args:
        path: The packed dictionary (default: the one shipped beside this module).
    """

    def __init__(self, path: Path = DATA) -> None:
        self._path = path

    def pronunciations(self, word: str) -> tuple[str, ...]:
        """Each way ``word`` (lower case, no apostrophe) is said, without stress, the commonest
        first; none when the dictionary does not list it."""
        # Two entries may differ in their stress only.
        said = (sounds.translate(PrintedIpa.NO_STRESS) for sounds in self._said(word))
        return tuple(dict.fromkeys(said))

    def ipa(self, word: str) -> str:
        """The commonest way ``word`` is said, as a learner's dictionary prints it
        (``"bɪˈhaɪnd"``); ``""`` when it is not listed."""
        said = self._said(word)
        return PrintedIpa.of(said[0]) if said else ""

    def _said(self, word: str) -> tuple[str, ...]:
        """``word``'s pronunciations as the file writes them."""
        lines, key = self._lines, word.encode("utf-8")
        low, high = 0, len(lines)
        while low < high:
            start = lines.rfind(b"\n", low, (low + high) // 2) + 1 or low
            end = lines.index(b"\n", start)
            found, *said = lines[start:end].split(b" ")
            if found == key:
                return tuple(sounds.decode("utf-8") for sounds in said)
            if found < key:
                low = end + 1
            else:
                high = start
        return ()

    @cached_property
    def _lines(self) -> bytes:
        return gzip.decompress(self._path.read_bytes())
