"""The card on the learner's screen, and a question about it (ADR-146).

:class:`CardOnScreen` is what of a card a question may send: its note's fields as stored, and
which note type and card template it is. As a passage it is a note like any other the Assistant
reads (kind ``note``, its fields as plain words, no picture or sound, a field that reads as an
instruction withheld), so an answer cites it ``[S1]`` and its chip shows what was read. It is sent
because the learner asked about it, whether or not they share their collection. Where they are
in a card asked in steps (:meth:`~omnia.core.reviewer.side.CardSteps.progress`) opens it: which
part is on screen, what they answered and what they missed.

A lesson's note is long, so a note is sent whole up to :attr:`CardOnScreen.MAX_CHARS`; past that
its longest fields give way first, so none pushes the others out.

:class:`CardQuestion` keeps apart what the learner asked and what the model reads: a saved prompt
holds the names of fields, and the text sent holds what those fields say. The scope guard reads
the first, never the second: a field is the learner's data, and its words say nothing about
whether the question is one to answer.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import ClassVar, Optional

from omnia.core.intelligence.assistant.collection.snapshot import (
    WITHHELD,
    field_text,
    quoted,
)
from omnia.core.intelligence.assistant.collection.view import NoteRow
from omnia.core.intelligence.assistant.guard.injection import InjectionDetector
from omnia.core.intelligence.assistant.knowledge.passage import Passage
from omnia.core.intelligence.assistant.knowledge.retrieval.collection_passages import (
    CollectionPassages,
)


@dataclass(frozen=True)
class CardOnScreen:
    """A card the reviewer shows (see the module docstring).

    Attributes:
        note_id: Its note's id.
        card_id: Its id.
        note_type_id: Its note type's id, as text (what a saved prompt is limited to).
        note_type: Its note type's name.
        template: Its card template's name.
        fields: Its note's fields by name, HTML as stored.
        progress: Where the learner is in a card asked in steps (``""``: an ordinary card).
    """

    #: The most of the card's fields a question sends (characters): a reading lesson of 13,000
    #: whole.
    MAX_CHARS: ClassVar[int] = 16_000
    #: The most of where the learner is.
    PROGRESS_CHARS: ClassVar[int] = 3000

    note_id: int
    card_id: int
    note_type_id: str
    note_type: str
    template: str
    fields: Mapping[str, str] = field(default_factory=dict)
    progress: str = ""

    @property
    def shortened(self) -> bool:
        """Whether a question sends less than the whole card (it holds too much)."""
        return sum(self._sizes()) > self.MAX_CHARS

    def _sizes(self) -> list[int]:
        return [len(field_text(value)) for value in self.fields.values()]

    def _share(self) -> int:
        """The most one field may take so that all of them together fit: a short one leaves
        what it does not need to the longer ones."""
        room, sizes = self.MAX_CHARS, sorted(self._sizes())
        for taken, size in enumerate(sizes):
            share = room // (len(sizes) - taken)
            if size > share:
                return share
            room -= size
        return self.MAX_CHARS

    def passage(self) -> Optional[Passage]:
        """The card as a source the model reads and cites (None when no field holds a word)."""
        note = CollectionPassages(field_chars=self._share()).note(
            NoteRow(self.note_id, self.note_type, 0, self.fields)
        )
        if note is None:
            return None
        here = f"{self._here()}\n" if self.progress.strip() else ""
        text = f"Card template: {quoted(self.template)}\n{here}{note.text}"
        return replace(note, text=text)

    def _here(self) -> str:
        """Where the learner is, first: a small model's window may cut what follows."""
        told = self.progress.strip()[: self.PROGRESS_CHARS]
        said = WITHHELD if InjectionDetector().detect(told) else told
        return f"Where the learner is:\n{said}"


@dataclass(frozen=True)
class CardQuestion:
    """A question about the card on the screen (see the module docstring).

    Attributes:
        card: The card.
        asked: What the learner typed, or the prompt as they saved it: what the scope guard
            reads.
        text: What the model is asked: ``asked`` with the names of fields replaced by what
            they hold.
        selection: The part of the card the learner selected, when the question does not
            already hold it (``""``: none).
    """

    card: CardOnScreen
    asked: str
    text: str
    selection: str = ""

    def prompt(self) -> str:
        """The question as the model is asked it, with what the learner selected."""
        if not self.selection.strip():
            return self.text
        return (
            f"{self.text}\n\nAbout the part the learner selected: "
            f"{quoted(self.selection, 500)}"
        )
