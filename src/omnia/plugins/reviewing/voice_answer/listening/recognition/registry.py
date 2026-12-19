"""The Bias recognition levels by the id the setting stores (pure).

Each level registers itself with ``@register_hint``; :meth:`HintRegistry.build` makes the one a
card's settings name. An id this build does not know (a newer build's, synced from another
computer) reads as Full (:meth:`~.strength.HintStrength.of`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Optional

from omnia.plugins.reviewing.voice_answer.listening.recognition.aids import HintAids
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    HintCard,
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import (
    FULL,
    HintStrength,
)


class HintRegistry(Mapping[str, type[RecognitionHint]]):
    """Level id -> the hint class that implements it, in registration order."""

    def __init__(self) -> None:
        self._classes: dict[str, type[RecognitionHint]] = {}

    def __getitem__(self, strength: str) -> type[RecognitionHint]:
        return self._classes[strength]

    def __iter__(self) -> Iterator[str]:
        return iter(self._classes)

    def __len__(self) -> int:
        return len(self._classes)

    def register(self, cls: type[RecognitionHint]) -> type[RecognitionHint]:
        """Class decorator: record ``cls`` under its ``strength``.

        Raises:
            ValueError: No ``strength``, or one already taken by another class.
        """
        if not cls.strength:
            raise ValueError(f"{cls.__name__} declares no bias recognition")
        existing = self._classes.get(cls.strength)
        if existing is not None and existing is not cls:
            raise ValueError(
                f"bias recognition {cls.strength!r} already registered to {existing.__name__}"
            )
        self._classes[cls.strength] = cls
        return cls

    def build(
        self, strength: object, card: HintCard, aids: Optional[HintAids] = None
    ) -> RecognitionHint:
        """The hint ``strength`` names (an unknown one: Full) for ``card``."""
        wanted = HintStrength.of(strength)
        cls = self._classes.get(wanted) or self._classes[FULL]
        return cls(card, aids)


#: Every level of this build.
HINTS = HintRegistry()
register_hint = HINTS.register
