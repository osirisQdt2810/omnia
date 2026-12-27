"""A field's text cut into rows, and a row into its parts (:class:`FieldRows`). Pure."""

from __future__ import annotations

import html
import re
from collections.abc import Iterable, Sequence
from typing import ClassVar


class FieldRows:
    """Reads and writes a field that holds one row a line, its parts between bars."""

    #: What parts a row; a part's own bar becomes a space.
    BAR: ClassVar[str] = "|"
    _BREAK: ClassVar[re.Pattern[str]] = re.compile(
        r"</(?:div|p|li)>|<br[^>]*>|<(?:div|p|li)[^>]*>", re.I
    )
    _TAG: ClassVar[re.Pattern[str]] = re.compile(r"<[^>]*>")

    @classmethod
    def read(cls, field: str) -> list[str]:
        """The rows of ``field`` as text, whatever tags the editor wrote them with; empty ones
        are left out."""
        text = html.unescape(cls._TAG.sub("", cls._BREAK.sub("\n", field)))
        rows = (row.strip() for row in text.replace("\xa0", " ").split("\n"))
        return [row for row in rows if row]

    @staticmethod
    def write(rows: Iterable[str]) -> str:
        """``rows`` of text as the field's HTML."""
        return "<br>".join(html.escape(row, quote=False) for row in rows)

    @classmethod
    def parts(cls, row: str) -> list[str]:
        """The parts of a row."""
        return [part.strip() for part in row.split(cls.BAR)]

    @classmethod
    def join(cls, parts: Sequence[str]) -> str:
        """``parts`` as one row; each on one line, with no bar of its own."""
        return f" {cls.BAR} ".join(
            " ".join(part.replace(cls.BAR, " ").split()) for part in parts
        )
