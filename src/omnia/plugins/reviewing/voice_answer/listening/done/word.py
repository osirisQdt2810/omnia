"""Whether a take said "done" (pure).

:class:`DoneWord` accepts a transcript only when, case-folded and with its punctuation taken
out, one of its words is exactly "done": "Done.", "um done" and "okay done" move on; "don",
"dawn", "down", "undone" and "doing" do not. No alias counts, and no fuzzy match: a word that
merely sounds close is a miss, said back to the learner, never a guess that answers the card.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re

#: The one word that moves on.
DONE = "done"
#: The language it is heard in, whatever the card's answers are in.
DONE_LANGUAGE = "en"

_WORDS = re.compile(r"[^\W_]+")


class DoneWord:
    """Says whether a transcript contains the word "done", and nothing looser."""

    @staticmethod
    def heard_in(transcript: str) -> bool:
        """Whether ``transcript`` holds the word "done" (case-folded, punctuation dropped)."""
        return DONE in _WORDS.findall(str(transcript or "").casefold())
