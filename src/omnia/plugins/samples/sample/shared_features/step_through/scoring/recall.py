"""A spoken part with nothing to grade it by: the share of its words said (:class:`WordRecall`).

Voice Answer grades a spoken part by its key phrases, or by the part matched as a whole when it
is short. A long part with no key phrase has neither, so it is scored here: the share of its
content words (four letters or more) that were said, each counted once.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re

_WORD = re.compile(r"[^\W_]{4,}")


class WordRecall:
    """Scores what was said of a part by the part's own words."""

    @staticmethod
    def ratio(expected: str, said: str) -> float:
        """The share of ``expected``'s content words found in ``said``, 0..1."""
        wanted = set(_WORD.findall((expected or "").casefold()))
        if not wanted:
            return 0.0
        heard = set(_WORD.findall((said or "").casefold()))
        return len(wanted & heard) / len(wanted)
