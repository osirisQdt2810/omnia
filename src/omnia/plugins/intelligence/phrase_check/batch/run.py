"""Checking the selected notes against their note type's rules (:class:`FixRun`).

The middle of "Fix phrases…": the notes have been read (a snapshot each), and nothing is
written yet. Each note is run through every rule of its note type, one model call per note that
gets past :meth:`~..fixing.policy.FixPolicy.before_check`, and what would be written is kept as a
:class:`PlannedFix` with the field values it was decided against — so the write can leave a note
alone that the learner edited meanwhile.

Runs OFF the Qt main thread, between notes it asks whether the learner pressed Cancel, and after
each it says how far it got. A note whose check fails is counted and the run goes on: one
provider hiccup must not cost the other notes their fixes.

Pure: no ``aqt``/``anki``; the checker, the cancel flag and the progress are handed in.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import text_of
from omnia.plugins.intelligence.phrase_check.checking.checker import PhraseCheckError
from omnia.plugins.intelligence.phrase_check.fixing import (
    FieldFix,
    FixPolicy,
    FixRule,
    FixTally,
    RuleBook,
)
from omnia.plugins.intelligence.phrase_check.wording.correction import Correction

logger = get_logger("phrase_check")


@dataclass(frozen=True)
class NoteSnapshot:
    """One selected note as it was read: its id, its note type's name and its fields."""

    note_id: int
    note_type: str
    fields: Mapping[str, str]


@dataclass(frozen=True)
class PlannedFix:
    """One dest field's new value, and the values it was decided against.

    Attributes:
        note_id: The note.
        rule: The rule that decided it (its field names).
        source: The source field's HTML when it was checked.
        before: The dest field's HTML when it was checked.
        after: What dest becomes.
    """

    note_id: int
    rule: FixRule
    source: str
    before: str
    after: str


@dataclass(frozen=True)
class FixPlan:
    """What a run would write, and how every note fared."""

    fixes: tuple[PlannedFix, ...] = ()
    tally: FixTally = field(default_factory=FixTally)


class FixRun:
    """Runs Phrase Check's rules over a snapshot of notes.

    Args:
        rules: The rules as stored when the run began.
        correct: Checks one sentence (the plugin's ``correct``: the clippers' checker).
    """

    def __init__(self, rules: RuleBook, correct: Callable[[str], Correction]) -> None:
        self._rules = rules
        self._correct = correct

    def pairs(
        self, notes: Iterable[NoteSnapshot]
    ) -> list[tuple[NoteSnapshot, FixRule]]:
        """Each note with each rule of its note type, in selection order then rule order."""
        return [
            (note, rule)
            for note in notes
            for rule in self._rules.for_note_type(note.note_type)
        ]

    def check(
        self,
        notes: Sequence[NoteSnapshot],
        *,
        cancelled: Callable[[], bool] = lambda: False,
        report: Callable[[int, int], None] = lambda done, total: None,
    ) -> FixPlan:
        """Check every note against its rules; write nothing.

        Args:
            notes: The selected notes, as read.
            cancelled: Whether the learner asked to stop; asked before each note.
            report: Told ``(done, total)`` after each note and rule.
        """
        pairs = self.pairs(notes)
        tally = FixTally()
        fixes: list[PlannedFix] = []
        for done, (note, rule) in enumerate(pairs, start=1):
            if cancelled():
                tally = replace(tally, stopped=True)
                break
            fix = self._fix(note, rule)
            tally = tally.counted(fix)
            if fix.status == FieldFix.CHANGED:
                policy = FixPolicy(rule)
                fixes.append(
                    PlannedFix(
                        note_id=note.note_id,
                        rule=rule,
                        source=policy.source(note.fields),
                        before=policy.dest(note.fields),
                        after=fix.value,
                    )
                )
            report(done, len(pairs))
        return FixPlan(tuple(fixes), tally)

    def _fix(self, note: NoteSnapshot, rule: FixRule) -> FieldFix:
        policy = FixPolicy(rule)
        decided = policy.before_check(note.fields)
        if decided is not None:
            return decided
        try:
            correction = self._correct(policy.sentence(note.fields))
        except PhraseCheckError as exc:
            logger.warning(
                "phrase_check: note %s was not checked: %s", note.note_id, exc
            )
            return FieldFix(FieldFix.FAILED, reason=text_of(exc))
        return policy.after_check(note.fields, correction)
