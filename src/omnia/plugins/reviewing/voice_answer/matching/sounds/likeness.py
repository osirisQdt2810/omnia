"""How alike two words sound, 0..1: what every sound algorithm answers (pure).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from functools import lru_cache
from typing import ClassVar, Optional

from omnia.core.language.i18n import Text


class SoundLikeness(ABC):
    """One way of scoring how alike two English words sound.

    To add one: a subpackage of :mod:`..sounds` whose class has a unique ``id`` and an EN/VI
    ``label`` and ``help``, and a ``share``, and is decorated with ``@register_sound``, imported in the package's ``__init__``.
    The Word match setting then offers it as one more tab.
    """

    #: The stored setting value (``word_sound``); never renamed once shipped (ADR-010).
    id: ClassVar[str]
    label: ClassVar[Text]
    help: ClassVar[Text]
    #: The sound's share of a pair this algorithm scored (the default, where it is a setting);
    #: the spelling has the rest.
    share: ClassVar[float]

    @abstractmethod
    def likeness(
        self, expected: Sequence[str], heard: Sequence[str]
    ) -> Optional[float]:
        """0..1: how alike the two sides sound, each the words of one run ("lobster", "pot")
        said together; None when this algorithm cannot say (a word it does not know)."""


# Cached: lining a long answer up compares the same words again in every run that holds them.
@lru_cache(maxsize=16384)
def levenshtein_ratio(a: str, b: str) -> float:
    """``1 - edit distance / longer length``: 1.0 for equal strings, 0.0 for nothing shared (the
    letters of a word, or its sounds written one character each)."""
    if not a or not b:
        return 1.0 if a == b else 0.0
    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, start=1):
        current = [i]
        for j, char_b in enumerate(b, start=1):
            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + (char_a != char_b),
                )
            )
        previous = current
    return 1.0 - previous[-1] / max(len(a), len(b))
