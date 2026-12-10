"""SQLite-backed log of the choices and quizzes Answer Grading graded (ADR-094).

One row per answer event in the ``answer_grading_choice_log`` table of the collection database:
the card, the study deck and the card's own deck, its note type, the kind (a choice picked or a
template's quiz), how many items were right of how many, and how long it took. The Choice tab
of the Statistics panel queries it. Like :class:`~.store.TypedAnswerLog`, the database handle
and the deck and note-type lookups are injected, so it never reaches for ``mw``. Custom tables
are not synced: each machine keeps its own.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import statistics
from collections.abc import Callable, Mapping
from typing import Any

from omnia.core.reviewer.answer_events import AnswerEvent
from omnia.plugins.grading.answer_grading.stats.store import (
    DbHandle,
    DeckProvider,
    DeckTree,
    now_ms,
)

_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS answer_grading_choice_log (
    id INTEGER PRIMARY KEY,
    ts_ms INTEGER NOT NULL,
    cid INTEGER NOT NULL,
    did INTEGER NOT NULL,        -- study deck at the time of review
    card_did INTEGER NOT NULL,   -- the card's own (home) deck
    ntid INTEGER NOT NULL,       -- the note type
    kind TEXT NOT NULL,          -- "choice" | "quiz"
    correct INTEGER NOT NULL,
    total INTEGER NOT NULL,
    elapsed_ms INTEGER NOT NULL
);
"""

_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS ix_answer_grading_choice_log_did_ts
ON answer_grading_choice_log(did, ts_ms);
"""

#: ``{note type id: name}`` for every note type (for the table by note type).
NoteTypeNames = Callable[[], Mapping[int, str]]


class ChoiceAnswerLog:
    """Persist and aggregate the choices and quizzes graded, in the collection database.

    Args:
        db: A handle exposing ``execute`` / ``scalar`` (e.g. ``mw.col.db``).
        deck_provider: ``(deck_id, deck_name)`` pairs, for the include-subdecks rollup.
        note_type_names: The note types' names; a note type it does not name reads as its id.
    """

    def __init__(
        self,
        db: DbHandle,
        *,
        deck_provider: DeckProvider | None = None,
        note_type_names: NoteTypeNames | None = None,
    ) -> None:
        self._db = db
        self._decks = DeckTree(deck_provider)
        self._names = note_type_names

    def ensure(self) -> None:
        """Create the table + index if they do not exist (idempotent)."""
        self._db.execute(_TABLE_SQL)
        self._db.execute(_INDEX_SQL)

    def insert(
        self, cid: int, did: int, card_did: int, ntid: int, event: AnswerEvent
    ) -> None:
        """Append one answer event, stamped with the current time."""
        self.ensure()
        self._db.execute(
            "INSERT INTO answer_grading_choice_log(ts_ms, cid, did, card_did, ntid, kind, "
            "correct, total, elapsed_ms) VALUES (?,?,?,?,?,?,?,?,?)",
            now_ms(),
            int(cid),
            int(did),
            int(card_did),
            int(ntid),
            str(event.kind),
            int(event.correct),
            int(event.total),
            int(event.elapsed_ms),
        )

    def query(
        self, did: int, include_subdecks: bool, start_ms: int, end_ms: int
    ) -> dict[str, Any]:
        """Aggregate the answers in ``did`` (and its subdecks) within ``[start_ms, end_ms)``.

        Only answers that asked something count (``0`` of ``0`` graded nothing).

        Returns:
            ``{"answers", "accuracy", "median_ms", "kinds": {"choice", "quiz"},
            "by_note_type": [{"note_type", "answers", "accuracy", "median_ms"}]}``:
            ``accuracy`` the share of items right, in percent; ``median_ms`` the median time
            per question; note types with the most answers first.
        """
        self.ensure()
        dids = self._decks.ids(did, include_subdecks)
        placeholders = ",".join("?" for _ in dids)
        rows = [
            (int(ntid), str(kind), int(correct), int(total), int(elapsed))
            for ntid, kind, correct, total, elapsed in self._db.execute(
                "SELECT ntid, kind, correct, total, elapsed_ms "
                "FROM answer_grading_choice_log "
                f"WHERE did IN ({placeholders}) AND ts_ms >= ? AND ts_ms < ? "
                "AND total > 0",
                *dids,
                int(start_ms),
                int(end_ms),
            )
        ]
        names = dict(self._names()) if self._names is not None else {}
        groups: dict[int, list[tuple[int, str, int, int, int]]] = {}
        for row in rows:
            groups.setdefault(row[0], []).append(row)
        by_note_type = [
            {"note_type": names.get(ntid, str(ntid)), **self._summary(group)}
            for ntid, group in sorted(groups.items(), key=lambda item: -len(item[1]))
        ]
        return {
            **self._summary(rows),
            "kinds": {
                kind: sum(1 for row in rows if row[1] == kind)
                for kind in ("choice", "quiz")
            },
            "by_note_type": by_note_type,
        }

    @staticmethod
    def _summary(rows: list[tuple[int, str, int, int, int]]) -> dict[str, Any]:
        """``{"answers", "accuracy", "median_ms"}`` of ``rows``."""
        right = sum(row[2] for row in rows)
        asked = sum(row[3] for row in rows)
        per_question = [row[4] / row[3] for row in rows]
        return {
            "answers": len(rows),
            "accuracy": 100.0 * right / asked if asked else 0.0,
            "median_ms": round(statistics.median(per_question)) if rows else 0,
        }
