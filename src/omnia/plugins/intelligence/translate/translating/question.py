"""What a remembered translation was the answer to (:class:`TranslationQuestion`)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

#: The file's name under ``user_files/``: scratch, whose loss costs a few model calls.
STORE_FILENAME = ".translate_cache.json"


@dataclass(frozen=True)
class TranslationQuestion:
    """A text, and everything else its translation depends on.

    The text counts as it is written: a line break or a question mark changes the translation.
    ``model`` is who answers, its provider included: the same id on two providers is two models.
    """

    text: str
    target: str
    model: str = ""
    instructions: str = ""

    def digest(self) -> str:
        """A stable, short id for this question."""
        raw = json.dumps([self.text, self.target, self.model, self.instructions])
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]
