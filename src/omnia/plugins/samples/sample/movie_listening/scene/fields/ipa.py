"""The note's IPA field: how each line is said, word by word (:class:`IpaRows`). Pure.

One row a line, under the line's own start, as the Words field has it::

    0:12.0 = ðə boʊt livz ət nun

as many items as the line has words, ``-`` for one nobody knows how to say. The card shows no IPA
for a line whose number of words changed since.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import ClassVar

from omnia.plugins.samples.sample.movie_listening.scene.fields.film_line import FilmLine
from omnia.plugins.samples.sample.movie_listening.scene.fields.lines import clock
from omnia.plugins.samples.sample.movie_listening.scene.fields.rows import FieldRows


class IpaRows:
    """Writes and reads the field."""

    #: Stands for a word nobody knows how to say.
    UNKNOWN: ClassVar[str] = "-"

    @classmethod
    def write(cls, said: Iterable[tuple[FilmLine, Sequence[str]]]) -> str:
        """The field for lines (in the clip's time), each with its words' IPA (``""``: not
        known). A line with no word known gets no row."""
        return FieldRows.write(
            f"{clock(line.start)} = {' '.join(ipa or cls.UNKNOWN for ipa in words)}"
            for line, words in said
            if any(words)
        )

    @classmethod
    def read(cls, field: str) -> dict[str, tuple[str, ...]]:
        """``{line start: its words' IPA}`` (``""``: not known)."""
        found = {}
        for row in FieldRows.read(field):
            start, equals, words = row.partition("=")
            if equals:
                found[start.strip()] = tuple(
                    "" if word == cls.UNKNOWN else word for word in words.split()
                )
        return found
