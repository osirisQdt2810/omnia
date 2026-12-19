"""One transcript the Scoring model weighs against what was heard (:class:`Candidate`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Candidate:
    """One transcript the Scoring model weighs against what was heard.

    Attributes:
        text: The transcript as sent.
        whole: A whole answer (else a phrase put in at ``span``).
        phrase: The words put in (``""`` for a whole answer).
        span: The transcript's words it replaces, ``[start, end)``.
        target: The answer, key phrase or stretch of the answer it puts in, as written.
        replaced: The transcript's words it replaces, as heard (the whole transcript for an
            answer).
        aligned: A stretch of the answer aligned with the transcript (else a key phrase).
    """

    text: str
    whole: bool = False
    phrase: str = ""
    span: tuple[int, int] = (0, 0)
    target: str = ""
    replaced: str = ""
    aligned: bool = False
