"""The Pronunciation check's modes, by id (pure).

Pure: no ``aqt``/``anki``. Each mode registers itself with ``@register_mode``; the settings offer
every id here, and :meth:`PronunciationModeRegistry.create` builds the chosen one. An id this
build does not know (a newer build's, synced) is read as :data:`DEFAULT_MODE` (ADR-010).
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping

from omnia.core.intelligence.speech.pronunciation.modes.contract import (
    PronunciationMode,
)
from omnia.core.language.i18n import Text

#: How the check listens unless set otherwise: words, as before Sounds existed.
DEFAULT_MODE = "words"


class PronunciationModeRegistry(Mapping[str, type[PronunciationMode]]):
    """Id -> mode class, in registration order."""

    def __init__(self) -> None:
        self._classes: dict[str, type[PronunciationMode]] = {}

    def __getitem__(self, mode_id: str) -> type[PronunciationMode]:
        return self._classes[mode_id]

    def __iter__(self) -> Iterator[str]:
        return iter(self._classes)

    def __len__(self) -> int:
        return len(self._classes)

    def register(self, cls: type[PronunciationMode]) -> type[PronunciationMode]:
        """Class decorator: record ``cls`` under its ``id``.

        Raises:
            ValueError: No ``id``, or an id already taken by another class.
        """
        if not cls.id:
            raise ValueError(f"{cls.__name__} declares no mode id")
        existing = self._classes.get(cls.id)
        if existing is not None and existing is not cls:
            raise ValueError(
                f"mode id {cls.id!r} already registered to {existing.__name__}"
            )
        self._classes[cls.id] = cls
        return cls

    def create(self, mode_id: str) -> PronunciationMode:
        """The mode stored as ``mode_id`` (else the default one)."""
        return (self._classes.get(mode_id) or self._classes[DEFAULT_MODE])()

    def labels(self) -> dict[str, Text]:
        """``{id: label}``, for the settings' choice."""
        return {mode_id: cls.label for mode_id, cls in self._classes.items()}

    def help(self) -> dict[str, Text]:
        """``{id: one line of help}``, for the settings' choice."""
        return {mode_id: cls.help for mode_id, cls in self._classes.items()}


MODES = PronunciationModeRegistry()
register_mode = MODES.register
