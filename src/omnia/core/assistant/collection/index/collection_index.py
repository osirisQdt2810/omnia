"""The learner's card templates and notes, indexed for the Assistant and kept up to date.

The collection facts (``snapshot_builder``) say what a deck and a note type ARE; a question about
what a card shows ("what does the back of my mean2word card show?") or about a card's content
needs the templates and the notes themselves, found by relevance (ADR-069). This index holds
them for the window's conversation and refreshes before each question, in two steps on two
threads:

1. :meth:`CollectionIndex.gather`, on Anki's collection thread: every note type's templates and
   styling (a few rows); the ids and modification times of the :attr:`CollectionIndex.MAX_NOTES`
   notes changed last; and the fields of only those that are new or changed since the last
   refresh. Notes only when the learner allows card contents.
2. :meth:`CollectionIndex.apply`, on the answer's worker: the passages updated, a note no longer
   among the last changed dropped, and the indexes rebuilt when anything changed (a few
   thousand short passages index in well under a second).

So the first question reads up to :attr:`MAX_NOTES` notes, and later ones only what the
learner edited since. Nothing is written, ever.

Thread-safe: ``gather`` and ``apply`` may run on different threads; the state they share is
swapped under a lock.

Pure: no ``aqt``/``anki``; the reads go through a :class:`~..collection_view.CollectionView`.
"""

from __future__ import annotations

import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import ClassVar, Optional

from omnia.core.assistant.collection.collection_view import (
    CollectionView,
    NoteRow,
    NoteTypeTemplates,
)
from omnia.core.assistant.collection.index.passages import CollectionPassages
from omnia.core.assistant.knowledge.passage import Passage
from omnia.core.assistant.retrieval.lexical import LexicalRetriever
from omnia.core.assistant.retrieval.picker import Pool
from omnia.core.assistant.retrieval.tokenizer import Tokenizer
from omnia.core.logging import get_logger

logger = get_logger("assistant")


@dataclass(frozen=True)
class CollectionReads:
    """What one refresh read from the collection (plain values, any thread).

    Attributes:
        templates: Every note type's templates and styling.
        stamps: ``(note id, modified)`` of the notes changed last, newest first (empty when
            notes were not read).
        notes: The fields of the notes new or changed since the last refresh.
        with_notes: Notes were read (the learner allows card contents).
    """

    templates: tuple[NoteTypeTemplates, ...] = ()
    stamps: tuple[tuple[int, int], ...] = ()
    notes: tuple[NoteRow, ...] = ()
    with_notes: bool = False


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
            known = {nid: mod for nid, (mod, _p) in self._notes.items()}
        changed = [nid for nid, mod in stamps if known.get(nid) != mod]
        rows = tuple(view.note_rows(changed)) if changed else ()
        return CollectionReads(templates, stamps, rows, with_notes=True)

    def apply(self, reads: CollectionReads) -> bool:
        """Bring the index up to ``reads`` (on the answer's worker). True when it changed."""
        with self._lock:
            changed = False
            if reads.templates != self._template_rows:
                self._template_rows = reads.templates
                self._templates = self._writer.templates(reads.templates)
                self._template_index = LexicalRetriever(
                    self._templates, self._tokenizer
                )
                changed = True
            notes = self._notes_after(reads)
            if notes != self._notes:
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
    ) -> dict[int, tuple[int, Optional[Passage]]]:
        if not reads.with_notes:
            return {}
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
