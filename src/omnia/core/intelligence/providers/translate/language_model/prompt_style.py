"""How one family of models is asked for a translation (:class:`PromptStyle`)."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class TranslationRequest:
    """What is asked: the text, the two languages by name, and the learner's wishes."""

    text: str
    target: str
    source: str = ""
    instructions: str = ""


@dataclass(frozen=True)
class Prompt:
    """The messages sent: the user's, and the system one (``""``: none is sent)."""

    user: str
    system: str = ""


class PromptStyle(ABC):
    """The wording one family of models was made for."""

    #: Which model ids are of this family (searched in the lowercased id).
    MODELS: ClassVar[re.Pattern[str]]

    def serves(self, model: str) -> bool:
        """Whether ``model`` is of this family."""
        return self.MODELS.search(model.lower()) is not None

    def of(self, model: str) -> PromptStyle:
        """The style for ``model`` of this family: itself, unless its generations differ."""
        return self

    @abstractmethod
    def prompt(self, request: TranslationRequest) -> Prompt:
        """The messages to send for ``request``."""
