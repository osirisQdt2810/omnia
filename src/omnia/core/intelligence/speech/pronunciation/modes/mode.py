"""What a Pronunciation check mode is: one way of listening to a take (pure).

Pure: no ``aqt``/``anki``. A mode is told the models it may use (:class:`CheckModels`) and
returns what was heard (a :class:`~..check.report.Heard`): the words always, and the sounds in a
mode that hears them. Modes register themselves (:mod:`.registry`); the check builds the one its
settings name.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.language.i18n import Text

if TYPE_CHECKING:
    from omnia.core.intelligence.speech.pronunciation.check.report import Heard


@dataclass(frozen=True)
class CheckModels:
    """The models a check may listen with.

    Attributes:
        words: The ``STTProvider`` that hears words (the grading model).
        sounds: The ``STTProvider`` of a phoneme model (None: none chosen).
    """

    words: Any
    sounds: Optional[Any] = None


class PronunciationMode(ABC):
    """One way of listening to a take: an id the settings store, its words, and ``listen``."""

    id: ClassVar[str] = ""
    label: ClassVar[Text]
    help: ClassVar[Text]
    #: Whether it needs a sounds model (the settings show that picker for it).
    hears_sounds: ClassVar[bool] = False

    @abstractmethod
    def listen(
        self,
        models: CheckModels,
        audio: bytes,
        mime: str,
        *,
        language: str,
        expected: str,
        model: str = "",
        prompt: str = "",
    ) -> Heard:
        """What ``models`` heard in ``audio``, lined up against ``expected``. Slow: off the Qt
        thread.

        Args:
            language: The language spoken (``""``: the model detects it).
            expected: The text meant (``""``: nothing to compare with).
            model: The word model asked for, named on the result when its reply names none.
            prompt: Sent to the word model only (a sounds model never gets one).
        """
