"""Which old Interview Speaking notes fold into which question note: :class:`InterviewMergePlan`.

Before 1.6.0 every Interview Speaking note made ONE card, picked by a marker field (AskCard,
OrderCard, ShadowCard or RunCard), so one interview question was spread over up to four notes.
From 1.6.0 one note holds the question and makes up to four cards from its content. This plan
folds an old Order, Shadow or Run note into the Ask note of the same question:

* the Ask note is found by the same Prompt (compared as plain text, case and spacing aside);
  when no single Ask note has it, by the same Topic plus the same StoryID and/or Beat;
* the old note's content goes where the question note's card reads it: an Order note's Options
  (its parts, in order) into **Parts**, a Shadow note's **Answer audio**, a Run note's
  **RunCues**;
* the Ask note's AskCard marker is cleared, so it makes its cards from its content.

Nothing is overwritten: a question note that already holds a different value for the field is
left alone and the old note is reported as skipped. An Ask note without an Answer is never a
target, nor one without a Prompt (a note with no marker needs both for its Ask card).
The old notes are never deleted; the applier suspends them and tags them
:data:`MERGED_TAG` (OD5). A merged question note has no marker any more, so it is no longer a
target: an old note added after a merge is reported as unmatched.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Optional

from omnia.core.language.notes import strip_markup

#: The tag an old note gets once it is folded into its question note.
MERGED_TAG = "omnia::merged"
#: Marker field -> the card an old note made.
MARKERS: Mapping[str, str] = {
    "AskCard": "Ask",
    "OrderCard": "Order",
    "ShadowCard": "Shadow",
    "RunCard": "Run",
}
#: An old note's card -> (its field, the question note's field that takes it).
CARRIED: Mapping[str, tuple[str, str]] = {
    "Order": ("Options", "Parts"),
    "Shadow": ("Answer audio", "Answer audio"),
    "Run": ("RunCues", "RunCues"),
}
#: A question note's cards, each with the content field that makes it (besides the Prompt).
_CARD_CONTENT = (
    ("Ask", "Answer"),
    ("Order", "Parts"),
    ("Shadow", "Answer audio"),
    ("Run", "RunCues"),
)
_SPACES = re.compile(r"\s+")


@dataclass(frozen=True)
class MergeNote:
    """One Interview Speaking note as the plan reads it.

    Attributes:
        note_id: The note.
        fields: Its stored fields (markup included).
        tags: Its tags.
    """

    note_id: int
    fields: Mapping[str, str]
    tags: tuple[str, ...] = ()

    def value(self, name: str) -> str:
        """Field ``name`` as stored, stripped (``""`` when missing)."""
        return str(self.fields.get(name, "") or "").strip()

    def plain(self, name: str) -> str:
        """Field ``name`` as plain text, for matching: no markup, case or spacing."""
        text = strip_markup(self.value(name), keep_line_breaks=False)
        return _SPACES.sub(" ", text).strip().casefold()

    @property
    def card(self) -> Optional[str]:
        """The card this old note was marked for, or None for a note with no marker."""
        return next((c for m, c in MARKERS.items() if self.value(m)), None)

    @property
    def merged(self) -> bool:
        """Already folded into a question note by an earlier run."""
        return any(tag.casefold() == MERGED_TAG for tag in self.tags)


@dataclass(frozen=True)
class Merge:
    """One question note and the old notes folded into it.

    Attributes:
        target: The Ask note that becomes the question note.
        sources: The old Order, Shadow and Run notes, in note-id order.
        changes: The fields the target gets (AskCard cleared included).
    """

    target: MergeNote
    sources: tuple[MergeNote, ...]
    changes: Mapping[str, str]

    def cards_after(self) -> tuple[str, ...]:
        """The cards the target makes once merged: Ask, plus one per content field filled."""
        fields = {**self.target.fields, **self.changes}
        if not str(fields.get("Prompt", "") or "").strip():
            return ()  # every card of a note with no marker needs the Prompt
        return tuple(
            card
            for card, needs in _CARD_CONTENT
            if str(fields.get(needs, "") or "").strip()
        )

    def describe(self) -> str:
        """One line of the dry run."""
        sources = ", ".join(f"{s.card} {s.note_id}" for s in self.sources)
        return (
            f"Ask {self.target.note_id} ({self.target.value('ID') or '-'}) <- {sources}; "
            f"cards: {' + '.join(self.cards_after())}"
        )


@dataclass(frozen=True)
class Skip:
    """An old note the plan leaves as it is, and why."""

    note: MergeNote
    reason: str

    def describe(self) -> str:
        """One line of the dry run."""
        return f"skip {self.note.card} {self.note.note_id}: {self.reason}"


@dataclass
class _Building:
    """A merge while the plan is built: the target, its sources and its field changes."""

    target: MergeNote
    sources: list[MergeNote] = field(default_factory=list)
    changes: dict[str, str] = field(default_factory=dict)

    def current(self, name: str) -> str:
        return self.changes.get(name, self.target.value(name))


class InterviewMergePlan:
    """The merges for one collection's Interview Speaking notes, worked out up front.

    Args:
        notes: Every note of the note type (old and new shape alike).
    """

    def __init__(self, notes: Iterable[MergeNote]) -> None:
        ordered = sorted(notes, key=lambda n: n.note_id)
        self._asks = [n for n in ordered if n.card == "Ask"]
        self._by_prompt: dict[str, list[MergeNote]] = {}
        for ask in self._asks:
            self._by_prompt.setdefault(ask.plain("Prompt"), []).append(ask)
        self._skipped: list[Skip] = []
        building: dict[int, _Building] = {}
        for note in ordered:
            if note.card in CARRIED and not note.merged:
                self._place(note, building)
        self._merges = [
            Merge(b.target, tuple(b.sources), dict(b.changes))
            for _, b in sorted(building.items())
            if b.sources
        ]

    def merges(self) -> list[Merge]:
        """The merges, by question note id."""
        return list(self._merges)

    def skipped(self) -> list[Skip]:
        """The old notes left as they are, with the reason."""
        return list(self._skipped)

    def report(self) -> list[str]:
        """The dry run: one line per merge, then one per skipped note, then a total."""
        folded = sum(len(m.sources) for m in self._merges)
        return [
            *(m.describe() for m in self._merges),
            *(s.describe() for s in self._skipped),
            f"{len(self._merges)} question notes, {folded} old notes folded in, "
            f"{len(self._skipped)} skipped",
        ]

    def _place(self, note: MergeNote, building: dict[int, _Building]) -> None:
        """Add ``note`` to its question note's merge, or record why it is skipped."""
        target, reason = self._target_of(note)
        if target is None:
            self._skipped.append(Skip(note, reason))
            return
        if not target.value("Prompt") or not target.value("Answer"):
            self._skipped.append(
                Skip(
                    note,
                    f"Ask {target.note_id} has no Prompt or no Answer, so it would lose its card",
                )
            )
            return
        source_field, target_field = CARRIED[str(note.card)]
        value = note.value(source_field)
        if not value:
            self._skipped.append(Skip(note, f"its {source_field} is empty"))
            return
        merge = building.setdefault(target.note_id, _Building(target))
        current = merge.current(target_field)
        if current and current != value:
            self._skipped.append(
                Skip(note, f"Ask {target.note_id} already has another {target_field}")
            )
            return
        merge.sources.append(note)
        merge.changes["AskCard"] = ""
        if not current:
            merge.changes[target_field] = value

    def _target_of(self, note: MergeNote) -> tuple[Optional[MergeNote], str]:
        """The Ask note of ``note``'s question, or None and why not."""
        prompt = note.plain("Prompt")
        same_prompt = self._by_prompt.get(prompt, []) if prompt else []
        if len(same_prompt) == 1:
            return same_prompt[0], ""
        keys = [k for k in ("StoryID", "Beat") if note.plain(k)]
        if not note.plain("Topic") or not keys:
            found = "several Ask notes have" if same_prompt else "no Ask note has"
            return (
                None,
                f"{found} its Prompt, and it has no Topic with a StoryID or Beat",
            )
        pool = [
            ask
            for ask in (same_prompt or self._asks)
            if all(ask.plain(k) == note.plain(k) for k in ("Topic", *keys))
        ]
        if len(pool) == 1:
            return pool[0], ""
        found = f"{len(pool)} Ask notes have" if pool else "no Ask note has"
        return None, f"{found} its Prompt or its Topic and {'/'.join(keys)}"
