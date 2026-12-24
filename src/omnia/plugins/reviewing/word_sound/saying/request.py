"""What a card asks to hear, checked (:class:`SayRequest`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.intelligence.speech.word_sound import WordSoundName
from omnia.core.language.notes import LanguageGuess

#: The longest word or phrase spoken, in characters.
MAX_TEXT = 200


@dataclass(frozen=True)
class SayRequest:
    """One word or phrase to hear.

    Attributes:
        raw: The text exactly as the template sent it: how it knows its answer.
        text: What is spoken (``raw`` without the spaces around it).
        language: What it is spoken in.
    """

    raw: str
    text: str
    language: str

    @classmethod
    def read(cls, data: Any) -> Optional[SayRequest]:
        """The request in ``data``, ``{"text": …, "lang": …}``; None for any other shape, an
        empty or too long text, or one no file can be named after. Without a ``lang`` the
        language is guessed from the text."""
        raw = data.get("text") if isinstance(data, dict) else None
        if not isinstance(raw, str):
            return None
        text = raw.strip()
        if not text or len(text) > MAX_TEXT or not WordSoundName(text).file_name:
            return None
        asked = data.get("lang")
        language = asked.strip() if isinstance(asked, str) else ""
        return cls(raw, text, language or LanguageGuess.of(text, fallback="en"))
