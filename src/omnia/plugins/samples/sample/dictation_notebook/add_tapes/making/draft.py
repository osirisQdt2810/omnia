"""One tape made, before anything is in the collection (:class:`TapeDraft`). Pure."""

from __future__ import annotations

import math
import shutil
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Optional

from omnia.core.language.i18n import Text
from omnia.core.language.notes.tables import FieldRows, TimedLine
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.phrasing import (
    PhraseRule,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading import OldTape


@dataclass(frozen=True)
class DraftLine:
    """One line of a tape.

    Attributes:
        letter: Its letter.
        text: What is written.
        vi: Its translation, as the old note has it.
        start: Where it begins in the sound, in seconds.
        end: Where it ends.
        phrases: Its key phrases.
        heard: What the sound says instead, or ``""``: the same.
    """

    letter: str
    text: str
    vi: str = ""
    start: float = 0.0
    end: float = 0.0
    phrases: tuple[str, ...] = ()
    heard: str = ""

    def as_heard(self) -> DraftLine:
        """The line with the sound's words, its phrases chosen anew where they are gone."""
        if not self.heard:
            return self
        # A longer line may have more worth learning than the phrase of the shorter one.
        as_long = len(self.heard.split()) == len(self.text.split())
        kept = as_long and all(
            PhraseRule.fits(self.heard, p, second=at > 0)
            for at, p in enumerate(self.phrases)
        )
        phrases = self.phrases if kept else PhraseRule.find(self.heard)
        return replace(self, text=self.heard, heard="", phrases=phrases)

    @property
    def row(self) -> str:
        """The line as a row of the note's ``Lines``: its times widened to a tenth."""
        return TimedLine(
            math.floor(self.start * 10) / 10,
            math.ceil(self.end * 10) / 10,
            PhraseRule.mark(self.text, self.phrases),
            self.vi,
        ).row


@dataclass(frozen=True)
class TapeDraft:
    """One tape.

    Attributes:
        old: The note it is made from.
        lines: Its lines; empty when it could not be cut.
        title: What stands over the card, or ``""``: the tape's own name.
        problem: Why it cannot be added, or None.
    """

    old: OldTape
    lines: tuple[DraftLine, ...] = ()
    title: str = ""
    problem: Optional[Text] = None

    @property
    def doubts(self) -> tuple[DraftLine, ...]:
        """The lines the sound says otherwise."""
        return tuple(line for line in self.lines if line.heard)

    def taking(self, letters: Sequence[str]) -> TapeDraft:
        """This tape with the sound's words in the lines ``letters``."""
        lines = (x.as_heard() if x.letter in letters else x for x in self.lines)
        return replace(self, lines=tuple(lines))

    @property
    def lines_field(self) -> str:
        """The note's ``Lines``."""
        return FieldRows.write(line.row for line in self.lines)


@dataclass
class TapesDraft:
    """Every tape made, and the folder of the sounds the learner may play again."""

    folder: Path
    tapes: list[TapeDraft] = field(default_factory=list)
    remarks: list[Text] = field(default_factory=list)

    @property
    def ready(self) -> list[TapeDraft]:
        """The tapes that can be added."""
        return [tape for tape in self.tapes if tape.problem is None]

    def sound_of(self, tape: TapeDraft) -> Path:
        """The WAV of ``tape``'s sound, in the draft's folder."""
        return self.folder / f"{tape.old.note_id}.wav"

    def discard(self) -> None:
        """Delete the sounds read; the learner's own files are elsewhere."""
        shutil.rmtree(self.folder, ignore_errors=True)
