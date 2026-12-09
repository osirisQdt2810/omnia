"""The rules that put Phrase Check to work on note types: note type · source field → dest field.

A rule says which field of a note type holds the sentence to check, which field receives the
fixed one, what is written there and what happens when that field already holds something.
The rules are stored as a plain list of tables in Phrase Check's section (``rules``), because
a learner can want two of them on one note type (an example sentence AND a definition, each
with its own fixed copy).

Read tolerantly and written by merging (CONVENTIONS, "Config schema"; ADR-010): a rule another
build wrote with a key this one does not know keeps that key through an edit here, an entry
this build cannot read is kept where it is and never drawn, and a value this build does not
know reads as the default rather than refusing the rule.

Pure: no ``aqt``/``anki``; the collection's fields are handed in.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import Text

#: What a rule writes into its dest field: the corrected text, or the corrected text with the
#: changed words marked (:class:`~.marking.ChangeMarks`).
WRITE_CORRECTED = "corrected"
WRITE_MARKED = "marked"
WRITES = (WRITE_CORRECTED, WRITE_MARKED)
WRITE_LABELS = {
    WRITE_CORRECTED: Text("Corrected text", "Câu đã sửa"),
    WRITE_MARKED: Text(
        "Corrected text with the changes marked", "Câu đã sửa, đánh dấu chỗ sửa"
    ),
}

#: What a rule does when its dest field already holds something. Skip is the default: a field
#: the learner filled or edited by hand is theirs, and a batch over a thousand notes must not
#: quietly replace it.
WHEN_SKIP = "skip"
WHEN_OVERWRITE = "overwrite"
WHEN_FILLED = (WHEN_SKIP, WHEN_OVERWRITE)
WHEN_FILLED_LABELS = {
    WHEN_SKIP: Text("Skip", "Bỏ qua"),
    WHEN_OVERWRITE: Text("Overwrite", "Ghi đè"),
}


@dataclass(frozen=True)
class FixRule:
    """One rule: where the sentence is read, where the fix goes, and how it is written."""

    note_type: str
    source_field: str
    dest_field: str
    write: str = WRITE_CORRECTED
    when_filled: str = WHEN_SKIP

    @classmethod
    def from_raw(cls, raw: object) -> Optional[FixRule]:
        """The rule a stored table describes, or None when it names no note type or field.

        A ``write`` or ``when_filled`` this build does not know reads as its default (ADR-010):
        the rule still runs, the way it ran before that value existed.
        """
        if not isinstance(raw, Mapping):
            return None
        note_type, source, dest = (
            str(raw.get(key) or "").strip()
            for key in ("note_type", "source_field", "dest_field")
        )
        if not (note_type and source and dest):
            return None
        write = str(raw.get("write") or "")
        when = str(raw.get("when_filled") or "")
        return cls(
            note_type,
            source,
            dest,
            write=write if write in WRITES else WRITE_CORRECTED,
            when_filled=when if when in WHEN_FILLED else WHEN_SKIP,
        )

    def to_raw(self) -> dict[str, str]:
        """The table this rule is stored as."""
        return {
            "note_type": self.note_type,
            "source_field": self.source_field,
            "dest_field": self.dest_field,
            "write": self.write,
            "when_filled": self.when_filled,
        }

    @property
    def marks_changes(self) -> bool:
        """Whether the fix is written with the changed words marked."""
        return self.write == WRITE_MARKED

    @property
    def overwrites(self) -> bool:
        """Whether a dest field that already holds something is written over."""
        return self.when_filled == WHEN_OVERWRITE

    def problem(self, fields: Optional[Sequence[str]] = None) -> Optional[Text]:
        """Why this rule cannot be saved, or None.

        Args:
            fields: The note type's fields, when the collection could be read. None skips the
                check that both fields exist (there is nothing to check them against).
        """
        if not self.note_type.strip():
            return Text("Pick a note type.", "Hãy chọn một note type.")
        if not self.source_field.strip() or not self.dest_field.strip():
            return Text(
                "Pick the field to read and the field to write.",
                "Hãy chọn field để đọc và field để ghi.",
            )
        if _same(self.source_field, self.dest_field):
            return Text(
                "The source and the destination must be different fields.",
                "Field nguồn và field đích phải là hai field khác nhau.",
            )
        if fields is not None:
            for name in (self.source_field, self.dest_field):
                if not any(_same(name, field) for field in fields):
                    return Text(
                        "{note_type} has no field {field}.",
                        "{note_type} không có field {field}.",
                    ).format(note_type=self.note_type, field=name)
        return None


class RuleBook:
    """Phrase Check's stored ``rules`` list: read tolerantly, edited by merging onto it.

    Args:
        raw: The stored list as it is (anything that is not a list reads as no rules).
    """

    def __init__(self, raw: object = None) -> None:
        self._raw: list[Any] = list(raw) if isinstance(raw, (list, tuple)) else []

    def entries(self) -> list[tuple[int, FixRule]]:
        """Every readable rule with its place in the stored list, in stored order."""
        found = []
        for index, raw in enumerate(self._raw):
            rule = FixRule.from_raw(raw)
            if rule is not None:
                found.append((index, rule))
        return found

    def rules(self) -> list[FixRule]:
        """Every readable rule, in stored order."""
        return [rule for _, rule in self.entries()]

    def for_note_type(self, note_type: str) -> list[FixRule]:
        """The rules of ``note_type``, in stored order (Anki's note type names are exact)."""
        return [rule for rule in self.rules() if rule.note_type == note_type]

    def conflict(self, rule: FixRule, index: Optional[int] = None) -> Optional[Text]:
        """Why ``rule`` clashes with another rule (not the one at ``index``), or None.

        Two rules writing one field of one note type would race over it, each overwriting or
        skipping because of the other, and which one wins would depend on the order they are
        listed in.
        """
        for other_index, other in self.entries():
            if other_index == index or other.note_type != rule.note_type:
                continue
            if _same(other.dest_field, rule.dest_field):
                return Text(
                    "Another rule already writes {field} on {note_type}.",
                    "Một quy tắc khác đã ghi vào {field} của {note_type}.",
                ).format(field=rule.dest_field, note_type=rule.note_type)
        return None

    def saved(self, rule: FixRule, index: Optional[int] = None) -> list[Any]:
        """The stored list with ``rule`` added (``index`` None) or written over the one at
        ``index``.

        Written over by merging: a key the stored table holds that this build does not know
        survives. An ``index`` past the end adds the rule.
        """
        stored = list(self._raw)
        if index is None or not 0 <= index < len(stored):
            stored.append(rule.to_raw())
            return stored
        current = stored[index]
        base = dict(current) if isinstance(current, Mapping) else {}
        stored[index] = {**base, **rule.to_raw()}
        return stored

    def removed(self, index: int) -> list[Any]:
        """The stored list without the entry at ``index`` (unchanged when there is none)."""
        stored = list(self._raw)
        if 0 <= index < len(stored):
            del stored[index]
        return stored


def _same(one: str, other: str) -> bool:
    """Whether two field names name one field.

    Case-insensitive, because Anki refuses two fields of one note type whose names differ only
    in case: "sentence" can only ever mean "Sentence".
    """
    return one.strip().lower() == other.strip().lower()
