"""The lines the sound says otherwise (:class:`DoubtSheet`), and which take its words. Pure.

A ticked line takes the sound's words. All start ticked: heard twice, the model was right each time
on the 200 sounds this was measured on. The learner plays a line to be sure.
"""

from __future__ import annotations

from collections import defaultdict
from difflib import SequenceMatcher
from typing import Any, Optional

from omnia.core.language.i18n import t, tr
from omnia.core.language.notes.tables import clock
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (
    DraftLine,
    TapeDraft,
    TapesDraft,
)

#: Words in a row, and whether the other line has others there.
Pieces = list[tuple[str, bool]]


def held_against(first: str, second: str) -> tuple[Pieces, Pieces]:
    """Two lines in pieces, those that differ told apart: capitals and signs do not count."""
    ours, theirs = first.split(), second.split()
    found: tuple[Pieces, Pieces] = ([], [])
    matcher = SequenceMatcher(
        None, [*map(_key, ours)], [*map(_key, theirs)], autojunk=False
    )
    for kind, a, b, c, d in matcher.get_opcodes():
        for pieces, words in ((found[0], ours[a:b]), (found[1], theirs[c:d])):
            if words:
                pieces.append((" ".join(words), kind != "equal"))
    return found


def _key(word: str) -> str:
    plain = "".join(
        c for c in word.lower().replace("’", "'") if c.isalnum() or c == "'"
    )
    return plain or word


class DoubtSheet:
    """The tapes made, and the ticks on their doubtful lines.

    Args:
        draft: The tapes.
    """

    #: The tapes left out that are named; the others are counted.
    NAMED = 5

    def __init__(self, draft: TapesDraft) -> None:
        self.draft = draft
        self._doubts = [(tape, line) for tape in draft.ready for line in tape.doubts]
        self._taken = set(range(len(self._doubts)))

    def tick(self, number: int, on: bool) -> None:
        """Have line ``number`` take the sound's words, or keep the note's."""
        if on and 0 <= number < len(self._doubts):
            self._taken.add(number)
        elif not on:
            self._taken.discard(number)

    def tick_all(self, on: bool) -> None:
        """Every line at once."""
        self._taken = set(range(len(self._doubts))) if on else set()

    def line(self, number: int) -> Optional[tuple[TapeDraft, DraftLine]]:
        """Line ``number`` and its tape, or None: there is no such."""
        return self._doubts[number] if 0 <= number < len(self._doubts) else None

    def chosen(self) -> list[TapeDraft]:
        """The tapes to add, with the sound's words where they are ticked."""
        taken: dict[int, list[str]] = defaultdict(list)
        for number in sorted(self._taken):
            tape, line = self._doubts[number]
            taken[tape.old.note_id].append(line.letter)
        return [tape.taking(taken[tape.old.note_id]) for tape in self.draft.ready]

    # --- what the page draws ------------------------------------------------------------------
    def payload(self) -> dict[str, Any]:
        """The step's state."""
        ready = self.draft.ready
        return {
            "head": t(
                "Tapes ready: {ready}. Lines that differ from the sound: {doubts}.",
                "Băng đã sẵn sàng: {ready}. Số câu khác với âm thanh: {doubts}.",
                ready=len(ready),
                doubts=len(self._doubts),
            ),
            "notes": self.notes(),
            "doubts": [
                self._doubt(number, tape, line)
                for number, (tape, line) in enumerate(self._doubts)
            ],
            "tapes": [
                {
                    "name": tape.old.name or tape.old.slug,
                    "title": tape.title,
                    "lines": len(tape.lines),
                }
                for tape in ready
            ],
            "ready": bool(ready),
            "add": t("Add tapes: {count}", "Thêm {count} băng", count=len(ready)),
            **self.ticks(),
        }

    def ticks(self) -> dict[str, Any]:
        """The lines ticked."""
        return {"taken": sorted(self._taken)}

    def notes(self) -> list[str]:
        """What to know of the tapes as a whole, and of those left out."""
        said = [tr(remark) for remark in self.draft.remarks]
        left = [tape for tape in self.draft.tapes if tape.problem is not None]
        said += [
            t(
                "Left out: {name}, {why}.",
                "Bỏ qua: {name}, {why}.",
                name=tape.old.name or tape.old.slug,
                why=tr(tape.problem) if tape.problem else "",
            )
            for tape in left[: self.NAMED]
        ]
        if len(left) > self.NAMED:
            said.append(
                t(
                    "And {count} more.",
                    "Và {count} băng khác.",
                    count=len(left) - self.NAMED,
                )
            )
        return said

    @staticmethod
    def _doubt(number: int, tape: TapeDraft, line: DraftLine) -> dict[str, Any]:
        note, sound = held_against(line.text, line.heard)
        return {
            "number": number,
            "letter": line.letter,
            "name": tape.old.name or tape.old.slug,
            "label": tape.old.label,
            "at": clock(line.start, tenths=False),
            "note": note,
            "sound": sound,
        }
