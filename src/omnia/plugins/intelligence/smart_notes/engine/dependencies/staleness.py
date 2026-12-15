"""Which of a note's derived fields went stale because the user edited a field.

Pure: no ``aqt``, no ``anki``. The review-edit refresher
(:mod:`omnia.plugins.intelligence.smart_notes.generation.edit_refresh`) snapshots a note when its
card is shown and reads it again after the answer lands; this module turns those two field maps into
the answer to "what has to be made again", in two steps that each carry a trap:

* **What counts as an edit.** Not every difference is the user's. Between the snapshot and the
  re-read, Omnia itself may have written the note — review-time pre-generation filling an empty
  field, or a refresh this module asked for on a sibling card. Treating those writes as edits
  would refresh what was just generated, whose write would then look like an edit at the next
  answer: a loop that spends provider money on every card. The provenance mark already answers
  "Omnia wrote this and nobody touched it since", so a value that passes
  :func:`~omnia.plugins.intelligence.smart_notes.generation.records.provenance.is_ours` is never an edit. Markup DOES count:
  changing which words of a formatted field are bold or underlined, with the visible text
  unchanged, is exactly the kind of edit the dependents must follow.
* **What depends on it.** Every enabled rule that reads an edited field is stale, and so is
  every rule reading one of THOSE (``Example`` → ``Example (vi)`` → its audio). The edges come
  from :func:`~omnia.plugins.intelligence.smart_notes.engine.rules.rule_prerequisites`, the one definition
  the ordering, the blocking and the graph view already share, so this cannot disagree with the
  run it schedules. That list includes ordering-only ``depends_on`` edges (a soft edge, an
  explicit edge onto a field the chain never opens) — deliberately: this is a conservative
  over-approximation. A field that did not strictly need remaking costs one provider call; a
  stale field the user believes was refreshed costs their trust in every refresh. The edited
  fields themselves are never returned — whatever the user typed is the one thing a refresh
  must not overwrite.
"""

from __future__ import annotations

import re
from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from omnia.plugins.intelligence.smart_notes.engine.rules import rule_prerequisites
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
    chain_reads_prompt,
)
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    is_status_field,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    is_ours,
    unstamp,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule

# Line breaks Anki's editor leaves at the END of a field on its own: a `<br>` after the last
# word, or an empty `<div><br></div>` line. Anchored to the end — a break INSIDE the text is
# the user's layout, and changing it is an edit.
_TRAILING_BREAKS_RE = re.compile(
    r"(?:\s|<br\s*/?>|<div>\s*<br\s*/?>\s*</div>)+$", re.IGNORECASE
)


@dataclass(frozen=True)
class FieldEdit:
    """The fields of ONE note the user changed by hand, and what that makes stale.

    ``fields`` keeps the note's own spelling of each name; every comparison against a rule is
    case-insensitive, because a prompt's ``{{example 1}}`` reads the field ``Example 1``.
    """

    note_id: int
    fields: frozenset[str]

    @classmethod
    def between(
        cls, note_id: int, before: Mapping[str, str], after: Mapping[str, str]
    ) -> FieldEdit:
        """The user's edits between two reads of the same note.

        Only names present in BOTH maps are compared: a field that appeared or vanished means
        the note type changed under the snapshot, which is not an edit the caller can act on.
        The generation-status field is never an edit either: Omnia rewrites it after every run,
        and a refresh triggered by its own bookkeeping would loop.
        """
        return cls(
            note_id,
            frozenset(
                name
                for name in before
                if name in after
                and not is_status_field(name)
                and _is_user_edit(str(before[name]), str(after[name]))
            ),
        )

    def __bool__(self) -> bool:
        """True when at least one field was edited."""
        return bool(self.fields)

    def merged(self, other: FieldEdit) -> FieldEdit:
        """Both edits as one, so a follow-up refresh covers everything still outstanding.

        Raises:
            ValueError: ``other`` is an edit of a different note.
        """
        if other.note_id != self.note_id:
            raise ValueError(
                f"cannot merge an edit of note {other.note_id} into note {self.note_id}"
            )
        return FieldEdit(self.note_id, self.fields | other.fields)

    def stale_fields(self, rules: Sequence[SmartNotesFieldRule]) -> list[str]:
        """The target fields to regenerate, in ``rules`` order.

        ``rules`` are the note type's compiled rules
        (:func:`~omnia.plugins.intelligence.smart_notes.engine.rules.compile_note_type_rules`): enabled,
        non-base and generatable. A disabled row is therefore neither returned nor traversed —
        nothing will regenerate it, so nothing downstream of it changes either.

        The walk goes THROUGH an edited field (the user fixed both ``Example`` and its
        translation: the translation's audio is still stale) but never returns one. ``seen`` is
        seeded with the edited set, which is also what lets a soft cycle terminate.
        """
        readers: dict[str, list[SmartNotesFieldRule]] = {}
        for rule in rules:
            for source in _reads(rule):
                readers.setdefault(source, []).append(rule)
        edited = {name.strip().lower() for name in self.fields}
        seen = set(edited)
        queue = deque(edited)
        while queue:
            for rule in readers.get(queue.popleft(), []):
                target = rule.target_field.strip().lower()
                if target not in seen:
                    seen.add(target)
                    queue.append(target)
        stale = seen - edited
        return [
            rule.target_field
            for rule in rules
            if rule.target_field.strip().lower() in stale
        ]


def _is_user_edit(before: str, after: str) -> bool:
    """Whether ``before`` → ``after`` is a change a human made.

    The HTML is compared, not the visible text: moving ``<b>``/``<u>`` onto other words of a
    formatted field is an edit (see :func:`_normalised` for the little that is ignored). A
    value Omnia has just written (stamped and untouched text, or a field holding only
    ``omnia-`` media) is not an edit either — see the module docstring for the loop that rule
    prevents. Editing a stamped field breaks its fingerprint, so a real edit of Omnia's text
    IS one; clearing a field is one too.
    """
    if _normalised(before) == _normalised(after):
        return False
    return not is_ours(after)


def _normalised(value: str) -> str:
    """``value`` with only the differences Anki's editor makes ON ITS OWN removed.

    Exactly three, each something a round trip through the editor produces without the user
    changing anything: Omnia's mark (re-stamping the same text), a non-breaking space for an
    ordinary one (``&nbsp;`` or U+00A0) together with runs of whitespace, and trailing line
    breaks. Everything else — tags included — is kept, because markup is content here.
    """
    text = unstamp(value).replace("&nbsp;", " ").replace("\u00a0", " ")
    text = _TRAILING_BREAKS_RE.sub("", text)
    return " ".join(text.split())


def _reads(rule: SmartNotesFieldRule) -> set[str]:
    """The fields ``rule`` depends on, lower-cased.

    :func:`~omnia.plugins.intelligence.smart_notes.engine.rules.rule_prerequisites` is the single source
    of truth for the edges, with two additions it deliberately leaves out because neither is a
    graph edge (the base field is always present):

    * a promptless row's base-field fallback — a promptless TTS row SPEAKS the base field;
    * the base field for any row whose chain does not read the prompt. Such tools take their
      inputs from params, and a param left blank defaults to the base field (``cloze``'s
      ``word_field``) without ever appearing as an edge. Over-approximated on purpose, like
      the rest of the closure.
    """
    reads = {name.strip().lower() for name, _kind in rule_prerequisites(rule)}
    if rule.source_is_base_fallback and rule.source_field:
        reads.add(rule.source_field.strip().lower())
    if rule.base_field and not chain_reads_prompt(rule.tools):
        reads.add(rule.base_field.strip().lower())
    return reads
