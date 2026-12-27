"""Leaves only what is said in a line (:class:`LineCleaner`). Pure.

Subtitles, and some speech models, write more than the words: who speaks (``JOHN:``, a dash for
each of two speakers), what is heard (``[door slams]``, ``(sighs)``), songs between notes, styling
tags, and the name of a subtitle site. None of it can be shadowed or written down, so it is taken
out, and a line with nothing left goes.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import replace

from omnia.plugins.samples.sample.movie_listening.scene.fields.film_line import FilmLine

#: Marks that say which way text runs, or nothing: they are not seen, and would hide a leading dash
#: and make two equal words differ.
_UNSEEN = re.compile("[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
_TAGS = re.compile(r"<[^>]*>|\{[^}]*\}")
_NOISE = re.compile(r"\[[^\]]*\]|\([^)]*\)|\*[^*]+\*")
_SONG = re.compile(r"[♪♫#]")
#: ``JOHN:``, ``Mrs. Smith:``, ``MAN 2:``; ``Remember: ...`` is speech, so a name is in capitals
#: or a title is before it.
_SPEAKER = re.compile(
    r"^\s*(?:[A-Z][A-Z0-9.'’&-]*(?: [A-Z0-9][A-Z0-9.'’&-]*){0,3}"
    r"|(?:Mr|Mrs|Ms|Dr)\.? [A-Z][a-z]+)\s*:\s+(?=\S)"
)
_DASH = re.compile(r"^\s*[-–—]\s*(?=\S)")
_CREDIT = re.compile(
    r"https?://|www\.|\b\w+\.(?:com|org|net|tv)\b"
    r"|\b(?:subtitles?|captions?|synced|corrected|ripped) (?:by|from)\b",
    re.I,
)
_SPACES = re.compile(r"\s+")
#: What some speech models write for a sound, alone on a line.
_SOUND = re.compile(r"^\W*(?:MUSIC|APPLAUSE|LAUGHTER|SILENCE|BLANK_AUDIO)\W*$")
_WORD = re.compile(r"[^\W_]")


class LineCleaner:
    """Cleans one language's lines."""

    def clean(self, lines: Iterable[FilmLine]) -> list[FilmLine]:
        """``lines`` with only their spoken words; the ones left empty are dropped."""
        kept = []
        for line in lines:
            text = self.words_of(line.text)
            if text:
                same = text.split() == line.text.split()
                kept.append(
                    replace(line, text=text, starts=line.starts if same else ())
                )
        return kept

    def words_of(self, text: str) -> str:
        """The spoken words of ``text`` on one row, or ``""``."""
        plain = _TAGS.sub("", _UNSEEN.sub("", text))
        if _CREDIT.search(plain):
            return ""
        rows = []
        for row in _NOISE.sub(" ", plain).split("\n"):
            if _SONG.search(row):
                continue  # sung, not said
            row = _SPEAKER.sub("", _DASH.sub("", row))
            rows.append(_DASH.sub("", row))
        # The bar separates the fields of the note's rows.
        said = _SPACES.sub(" ", " ".join(rows).replace("|", " ")).strip()
        return said if _WORD.search(said) and not _SOUND.match(said) else ""
