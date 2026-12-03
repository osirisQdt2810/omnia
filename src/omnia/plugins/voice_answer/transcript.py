"""Turning what a speech model heard into what a learner would have typed (pure).

A speech model writes prose: it capitalises nothing it was not told to, but it punctuates, and
it ends a sentence with a full stop the learner never "typed". Anki's typed-answer comparison
counts that stop as a wrong character, so it is removed here — and nothing else is changed,
because every further rewrite is a guess about what the learner meant.
"""

from __future__ import annotations

import re

_SPACES = re.compile(r"\s+")
#: Sentence-final dots only (a full stop, an ellipsis, a CJK full stop). ``?`` and ``!`` stay:
#: an answer that is a question ("How are you?") is typed with its mark.
_TRAILING_STOPS = ".…。"


class TranscriptCleaner:
    """Trivial normalisation of a transcript before it is used as a typed answer."""

    def clean(self, text: str) -> str:
        """Collapse whitespace and drop sentence-final full stops.

        Args:
            text: The raw transcript.

        Returns:
            The cleaned text; ``""`` for silence.
        """
        collapsed = _SPACES.sub(" ", text or "").strip()
        return collapsed.rstrip(_TRAILING_STOPS).rstrip()
