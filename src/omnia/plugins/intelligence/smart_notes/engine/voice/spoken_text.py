"""A text as a voice should read it: a dictionary's short forms in full.

Pure: no ``aqt``/``anki``. A learner writes "attribute sth to sb"; a voice spells the letters. Only
what is spoken changes, never the note.
"""

from __future__ import annotations

import re


class SpokenText:
    """Writes ``sb``, ``sth`` and their like in full, for an English voice."""

    _SOMEONE = r"(?:sb|smb|sbd|s\.o\.?)"
    _SOMETHING = r"(?:sth|smth|s\.th\.?)"
    #: "So" is someone only beside a "/": "So far so good" is not about anybody.
    _FORMS = (
        (
            re.compile(r"(?<![\w.])so\s*/\s*(?:sth|st)\b", re.IGNORECASE),
            "someone/something",
        ),
        (
            re.compile(r"(?<![\w.])(?:sth|st)\s*/\s*so\b", re.IGNORECASE),
            "something/someone",
        ),
        (
            re.compile(rf"(?<![\w.]){_SOMEONE}(?=[’']s\b)", re.IGNORECASE),
            "someone",
        ),
        (
            re.compile(rf"(?<![\w.]){_SOMEONE}(?![\w’'.]*\w)", re.IGNORECASE),
            "someone",
        ),
        (
            re.compile(rf"(?<![\w.]){_SOMETHING}(?=[’']s\b)", re.IGNORECASE),
            "something",
        ),
        (
            re.compile(rf"(?<![\w.]){_SOMETHING}(?![\w’'.]*\w)", re.IGNORECASE),
            "something",
        ),
        # Lower case, a word of its own, no full stop: "21st", "St. Helens" and "Main st." stay.
        (re.compile(r"(?<![\w.’'])st(?![\w.’'])"), "something"),
        (
            re.compile(r"\b(someone|something)\s*/\s*(?=(?:someone|something)\b)"),
            r"\1 or ",
        ),
    )

    #: How a voice names its language: "en-US-JennyNeural", "vi-VN-…".
    _TAG = re.compile(r"^([a-z]{2,3})(?:-|$)", re.IGNORECASE)

    @classmethod
    def for_voice(cls, text: str, lang: str | None, voice: str | None = None) -> str:
        """``text`` as a voice should read it; one known to speak another language gets it as is."""
        tag = cls._TAG.match(lang or "") or cls._TAG.match(voice or "")
        if tag and tag.group(1).lower() != "en":
            return text
        for form, full in cls._FORMS:
            text = form.sub(full, text)
        return text
