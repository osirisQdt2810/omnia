"""One answer a Level-2 target holds (:class:`Item`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    """One item of a target field, as a round asks it.

    Attributes:
        text: The item as the note writes it, as plain text: shown on the card's back with
            its details (``bounce back (phr. v): to recover quickly``).
        answer: The part of it that is the answer (``bounce back``).
        clip: The audio file of this item in the target's Sound field (``""``: none matched).
    """

    text: str
    answer: str
    clip: str = ""
