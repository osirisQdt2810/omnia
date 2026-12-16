"""Anki's two ways a field holds audio: ``[sound:x]`` and an HTML5 ``<audio src="x">``.

Pure: no ``aqt``/``anki`` imports. The one place that writes the HTML5 form and reads it back
(ADR-102): Smart Notes writes it into a field, the Sample Library converts ``[sound:]`` fields
to it, and :class:`~omnia.core.language.notes.field_kind.FieldKind` counts it as audio.

A ``[sound:]`` tag is played by Anki itself (desktop queues it on show; every client draws its
own ▶). An ``<audio>`` element is plain HTML: Anki queues nothing, and the card's template
plays it — so one field serves every Anki client with no second "filename" copy beside it.
Anki's Check Media reads ``src`` of ``<audio>``/``<source>`` as a media reference (rslib's
media regex), so the file is neither "unused" nor left out of an ``.apkg``.
"""

from __future__ import annotations

import html
import re
from typing import ClassVar

_SOUND_RE = re.compile(r"\[sound:([^\]]+)\]", re.IGNORECASE)
# ``src`` of an <audio> or <source> element: double-quoted, single-quoted or unquoted, as
# rslib's media reference regex reads it.
_SRC_RE = re.compile(
    r"<(?:audio|source)\b[^>]*?\bsrc\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s\"'>]+))",
    re.IGNORECASE,
)


class AudioTag:
    """Writes and reads a field's audio references, in both of Anki's forms."""

    #: The Smart Notes row option (``audio_tag``) that asks for the HTML5 form.
    HTML5: ClassVar[str] = "html5"

    @staticmethod
    def html5(filename: str) -> str:
        """``<audio src="NAME" preload="none"></audio>`` for a media file's name.

        The name is HTML-escaped (``&``, ``<``, ``>``, ``"``), never percent-encoded: Check
        Media compares the decoded attribute with the file's own name, and Anki's desktop
        encodes it for display itself. ``preload="none"``: a card never fetches a clip it does
        not play.
        """
        return (
            f'<audio src="{html.escape(filename, quote=True)}" preload="none"></audio>'
        )

    @staticmethod
    def sources(value: str) -> tuple[str, ...]:
        """The file names the ``<audio>``/``<source>`` elements of ``value`` point at.

        Entities decoded (``x&amp;y.mp3`` is ``x&y.mp3``), blank ones dropped, in order.
        """
        found = (
            html.unescape(a or b or c).strip()
            for a, b, c in _SRC_RE.findall(value or "")
        )
        return tuple(name for name in found if name)

    @classmethod
    def from_sound_tags(cls, value: str) -> str:
        """``value`` with each ``[sound:x]`` turned into :meth:`html5` of ``x``.

        Everything else is left as it is, so running it twice changes nothing. ``x`` is
        unescaped first: inside a field it is already HTML (``[sound:x&amp;y.mp3]``).
        """
        return _SOUND_RE.sub(
            lambda m: cls.html5(html.unescape(m.group(1).strip())), value or ""
        )
