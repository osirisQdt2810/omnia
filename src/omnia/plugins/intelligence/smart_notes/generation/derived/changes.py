"""Running the derived rows over one note and keeping only what changed (:class:`DerivedPass`).

Pure: no ``aqt``/``anki`` import. The note arrives as a plain field map and the media write is
an injected ``materialize``, so the pass is tested with fakes.

A derived row run with its overwrite switch on hands back a value for every note, and on most
notes it is the value already there. Writing those would touch every note of the type — a
modified note for each of them in the next sync — so only a field whose visible value differs
becomes a :class:`FieldChange`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from omnia.core.system.concurrency.dispatch import SEQUENTIAL_DISPATCH
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    ALWAYS,
    to_store,
    unstamp,
)

if TYPE_CHECKING:
    from omnia.core.system.concurrency.dispatch import Dispatch
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesNoteTypeConfig
    from omnia.plugins.intelligence.smart_notes.engine import (
        GenerationResult,
        GenerationService,
    )

_Materializer = Callable[[Any, "GenerationResult"], str]


@dataclass(frozen=True)
class FieldChange:
    """One field of one note to rewrite.

    ``before`` is the value the pass read, so the writer can leave a field the learner changed
    meanwhile alone; ``value`` is what to store (Omnia's mark already applied).
    """

    note_id: int
    field: str
    before: str
    value: str


class DerivedPass:
    """Runs a refresh config over notes and reports the fields whose value changed.

    Args:
        service: Smart Notes' generation service.
        config: The refresh config (:meth:`DerivedRows.run_config`).
        overwrite_scope: Which existing content may be replaced — the learner's own setting.
        dispatch: How one dependency level's fields are run.
    """

    def __init__(
        self,
        service: GenerationService,
        config: SmartNotesNoteTypeConfig,
        *,
        overwrite_scope: str = ALWAYS,
        dispatch: Dispatch = SEQUENTIAL_DISPATCH,
    ) -> None:
        self._service = service
        self._config = config
        self._scope = overwrite_scope
        self._dispatch = dispatch
        #: The notes on which a row BROKE (its chain errored after its fallbacks), in order. A
        #: row that only declined (nothing to make) is not a failure.
        self.failed_notes: list[int] = []

    def changes_for(
        self,
        note_id: int,
        fields: Mapping[str, str],
        materialize: _Materializer,
    ) -> list[FieldChange]:
        """The fields of one note whose refreshed value differs from what it holds.

        A field the run blocked or could not make is simply not changed; a note where one broke
        is listed in :attr:`failed_notes`.
        """
        results, _blocked, failed = self._service.generate_note(
            self._config,
            dict(fields),
            overwrite_scope=self._scope,
            materialize=materialize,
            note_id=note_id,
            dispatch=self._dispatch,
        )
        if any(getattr(item, "kind", "error") == "error" for item in failed):
            self.failed_notes.append(note_id)
        changes: list[FieldChange] = []
        for rule, result in results:
            name = rule.target_field
            if name not in fields:
                continue
            value = to_store(materialize(rule, result), result.kind)
            before = str(fields[name])
            if unstamp(value).strip() != unstamp(before).strip():
                changes.append(FieldChange(note_id, name, before, value))
        return changes
