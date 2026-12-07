"""The learner's card templates and notes, indexed for the Assistant and kept up to date.

The collection facts (``snapshot_builder``) say what a deck and a note type ARE; a question about
what a card shows ("what does the back of my mean2word card show?") or about a card's content
needs the templates and the notes themselves, found by relevance (ADR-069). This index holds
them for the window's conversation and refreshes before each question, in two steps on two
threads:

1. :meth:`CollectionIndex.gather`, on Anki's collection thread: every note type's templates,
   styling and field names (a few rows); and, when asked for notes, the ids and modification
   times of the :attr:`CollectionIndex.MAX_NOTES` notes changed last and the fields of only
   those new or changed since the last refresh.
2. :meth:`CollectionIndex.apply`, on the answer's worker: the passages updated, a note no longer
   among the last changed dropped, and the indexes rebuilt when anything changed (a few
   thousand short passages index in well under a second).

Notes are asked for only when a question wants them (``CollectionContext.pools``), so the first
such question reads up to :attr:`MAX_NOTES` notes, and later ones only what the learner edited
since. Renaming a note type or a field changes no note's modification time: a change to the
note types drops every note read, to be read again under the new names
(:meth:`CollectionIndex.forget_notes` drops them too, when card contents are no longer
allowed). Nothing is written, ever.

Thread-safe: ``gather`` and ``apply`` may run on different threads; the state they share is
swapped under a lock.

Pure: no ``aqt``/``anki``; the reads go through a :class:`~...collection.view.CollectionView`.
"""

from __future__ import annotations

import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.collection.view import (
    CollectionView,
    NoteRow,
    NoteTypeTemplates,
)
from omnia.core.intelligence.assistant.knowledge.passage import Passage
from omnia.core.intelligence.assistant.knowledge.retrieval.collection_passages import (
    CollectionPassages,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.lexical import (
    LexicalRetriever,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.picker import Pool
from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import Tokenizer

logger = get_logger("assistant")


@dataclass(frozen=True)
class CollectionReads:
    """What one refresh read from the collection (plain values, any thread).

    Attributes:
        templates: Every note type's templates, styling and field names.
        stamps: ``(note id, modified)`` of the notes changed last, newest first; None when
            notes were not read (the notes already held are kept).
        notes: The fields of the notes new or changed since the last refresh.
    """

    templates: tuple[NoteTypeTemplates, ...] = ()
    stamps: Optional[tuple[tuple[int, int], ...]] = None
    notes: tuple[NoteRow, ...] = ()


class CollectionIndex:
    """The learner's templates and notes as passages (see the module docstring).

    Args:
        tokenizer: Cuts passages and questions the same way.
        passages: Writes rows as passages.
    """

    #: The most notes indexed: the ones changed last.
    MAX_NOTES: ClassVar[int] = 3000

    def __init__(
        self, tokenizer: Tokenizer, passages: Optional[CollectionPassages] = None
    ) -> None:
        self._tokenizer = tokenizer
        self._writer = passages or CollectionPassages()
        self._lock = threading.Lock()
        self._templates: list[Passage] = []
        self._template_rows: tuple[NoteTypeTemplates, ...] = ()
        self._notes: dict[int, tuple[int, Optional[Passage]]] = {}
        self._template_index = LexicalRetriever([], tokenizer)
        self._note_index = LexicalRetriever([], tokenizer)

    # --- refreshing ---------------------------------------------------------------------
    def gather(self, view: CollectionView, *, notes: bool) -> CollectionReads:
        """The reads one refresh needs (on the collection thread; reads only what changed)."""
        templates = tuple(view.note_type_templates())
        if not notes:
            return CollectionReads(templates=templates)
        stamps = tuple(view.note_stamps(self.MAX_NOTES))
        with self._lock:
            same_types = templates == self._template_rows
            known = {nid: mod for nid, (mod, _p) in self._notes.items()}
        changed = [
            nid for nid, mod in stamps if not same_types or known.get(nid) != mod
        ]
        rows = tuple(view.note_rows(changed)) if changed else ()
        return CollectionReads(templates, stamps, rows)

    def forget_notes(self) -> None:
        """Drop every note read (the learner no longer allows card contents)."""
        with self._lock:
            if self._notes:
                self._notes = {}
                self._note_index = LexicalRetriever([], self._tokenizer)

    def apply(self, reads: CollectionReads) -> bool:
        """Bring the index up to ``reads`` (on the answer's worker). True when it changed."""
        with self._lock:
            changed = False
            if reads.templates != self._template_rows:
                if reads.stamps is None:
                    # A renamed note type or field: notes read under the old names go.
                    self._notes = {}
                    self._note_index = LexicalRetriever([], self._tokenizer)
                self._template_rows = reads.templates
                self._templates = self._writer.templates(reads.templates)
                self._template_index = LexicalRetriever(
                    self._templates, self._tokenizer
                )
                changed = True
            notes = self._notes_after(reads)
            if notes is not None and notes != self._notes:
                self._notes = notes
                self._note_index = LexicalRetriever(
                    [p for _mod, p in notes.values() if p is not None], self._tokenizer
                )
                changed = True
        if changed:
            logger.info(
                "assistant: collection index, %d template passages, %d notes",
                len(self._templates),
                len(self._notes),
            )
        return changed

    def _notes_after(
        self, reads: CollectionReads
    ) -> Optional[dict[int, tuple[int, Optional[Passage]]]]:
        """The notes after ``reads`` (None: notes were not read, those held stay)."""
        if reads.stamps is None:
            return None
        fresh = {row.id: row for row in reads.notes}
        notes: dict[int, tuple[int, Optional[Passage]]] = {}
        for nid, mod in reads.stamps:
            row = fresh.get(nid)
            if row is not None:
                notes[nid] = (mod, self._writer.note(row))
            elif nid in self._notes and self._notes[nid][0] == mod:
                notes[nid] = self._notes[nid]
        return notes

    # --- what it offers -----------------------------------------------------------------
    def note_types(self) -> dict[str, tuple[str, ...]]:
        """The note types each name stands for: a note type's own name, and each card
        template's name (``mean2word``), which may be in several note types."""
        names: dict[str, list[str]] = {}
        for row in self._template_rows:
            for name in (row.name, *(t.name for t in row.templates)):
                kinds = names.setdefault(name, [])
                if row.name not in kinds:
                    kinds.append(row.name)
        return {name: tuple(kinds) for name, kinds in names.items()}

    def templates_of(self, note_types: Sequence[str]) -> list[Passage]:
        """Every template passage of ``note_types``, in the index's order."""
        wanted = set(note_types)
        with self._lock:
            return [p for p in self._templates if p.ref.key in wanted]

    def template_pool(self, k: int, named: Sequence[str] = ()) -> Pool:
        """The templates as a pool: the ``named`` note types' first."""
        return Pool(self._template_index, k, tuple(named))

    def note_pool(self, k: int, named: Sequence[str] = ()) -> Pool:
        """The notes as a pool: notes of the ``named`` note types first."""
        return Pool(self._note_index, k, tuple(named))

    @property
    def sizes(self) -> Mapping[str, int]:
        """How many template passages and notes it holds (for the log)."""
        return {"templates": len(self._templates), "notes": len(self._notes)}
