"""The deck whose notes become tapes (:class:`DeckForm`), and what is in it. Pure."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import t
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading import OldTape

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.job import (
        Models,
    )


@dataclass(frozen=True)
class DeckContent:
    """What a deck holds: the tapes not made yet, how many are, and the deck they go to."""

    tapes: Sequence[OldTape]
    made: int
    target: str


class DeckForm:
    """The decks to choose from, and what the one chosen holds.

    Args:
        decks: The names of the learner's decks, in their order.
        chosen: The one to begin with.
        installed: Whether the sample is there to add tapes to.
    """

    def __init__(self, decks: Sequence[str], chosen: str, *, installed: bool) -> None:
        self.decks = list(decks)
        self.chosen = chosen if chosen in self.decks else (self.decks or [""])[0]
        self.installed = installed
        self.content: Optional[DeckContent] = None

    def choose(self, deck: str) -> bool:
        """Choose ``deck``; whether that is another one, whose notes are to be read."""
        if deck == self.chosen or deck not in self.decks:
            return False
        self.chosen, self.content = deck, None
        return True

    @property
    def tapes(self) -> Sequence[OldTape]:
        """The tapes to make."""
        return self.content.tapes if self.content is not None else ()

    def payload(self, *, codec: bool) -> dict[str, Any]:
        """What the page draws; ``codec``: what the sounds are read with is installed."""
        content = self.content
        return {
            "decks": self.decks,
            "chosen": self.chosen,
            "looking": self.installed and content is None,
            "new": len(content.tapes) if content else 0,
            "made": content.made if content else 0,
            "found": self._found(),
            "target": content.target if content and content.tapes else "",
            "ready": bool(self.tapes) and codec,
        }

    def _found(self) -> str:
        if not self.installed:
            return t(
                "Install the sample Dictation Notebook first.",
                "Hãy cài mẫu Dictation Notebook trước.",
            )
        if self.content is None:
            return ""
        return self.told(
            len(self.content.tapes), self.content.made, self.content.target
        )

    @staticmethod
    def told(new: int, made: int, target: str) -> str:
        """What was found in a deck, in the learner's language; ``{deck}`` stands for
        ``target``, which the page draws in bold."""
        if not new and not made:
            return t(
                "No such notes in this deck.", "Deck này không có note nào như vậy."
            )
        if not new:
            return t(
                "Every tape of this deck is made already.",
                "Mọi băng của deck này đã được tạo.",
            )
        return (
            t("The new tapes go to {deck}.", "Băng mới nằm ở {deck}.") if target else ""
        )

    @staticmethod
    def who(models: Models) -> str:
        """Which models hear and choose."""
        none = t("none", "không có")
        hears = (models.stt.model or models.stt.name) if models.stt else none
        if not models.compare:
            hears = t("switched off", "đã tắt")
        chooses = str(getattr(models.llm, "model", "") or "") if models.llm else none
        return t(
            "Hears the sounds: {hears}. Chooses the key phrases: {chooses}.",
            "Nghe âm thanh: {hears}. Chọn cụm từ chính: {chooses}.",
            hears=hears,
            chooses=chooses or t("your text model", "model văn bản của bạn"),
        )
