"""A collection and cards just real enough for the Memory Stages glue (no Anki needed)."""

from __future__ import annotations

import fnmatch
import json
import types
from typing import Any, Optional

TODAY = 100
NOW = 1_800_000_000.0
DAY = 86_400


class FakeCard:
    """The attributes and methods ``anki_compat``'s card helpers read."""

    def __init__(
        self,
        cid: int,
        nid: int,
        template: str,
        *,
        note_type: str = "Vocab",
        ctype: int = 0,
        queue: Optional[int] = None,
        ivl: int = 0,
        due: int = 0,
        stability: Optional[float] = None,
        days_since_review: Optional[float] = None,
        custom: Optional[dict] = None,
        reps: int = 0,
        lapses: int = 0,
        col: Optional[FakeCollection] = None,
    ) -> None:
        self.id = cid
        self.reps = reps
        self.lapses = lapses
        self.nid = nid
        self.type = ctype
        self.queue = ctype if queue is None else queue
        self.ivl = ivl
        self.due = due
        self.odid = 0
        self.odue = 0
        self.memory_state = (
            types.SimpleNamespace(stability=stability, difficulty=5.0)
            if stability
            else None
        )
        self.decay = 0.5 if stability else None
        self.last_review_time = (
            int(NOW - days_since_review * DAY)
            if days_since_review is not None
            else None
        )
        self.custom_data = json.dumps(custom) if custom else ""
        self._template = template
        self._note_type = note_type
        self._col = col

    def template(self) -> dict:
        return {"name": self._template}

    def note_type(self) -> dict:
        return {"name": self._note_type}

    def note(self) -> Any:
        col = self._col
        return types.SimpleNamespace(
            cards=lambda: [c for c in col.cards.values() if c.nid == self.nid]
        )

    def custom(self) -> dict:
        return json.loads(self.custom_data) if self.custom_data else {}


class FakeCollection:
    """Card storage + the scheduler/undo calls a sweep makes, all recorded."""

    def __init__(self, *, fsrs: bool = True) -> None:
        self.cards: dict[int, FakeCard] = {}
        self.calls: list[tuple] = []
        self.sched = types.SimpleNamespace(
            today=TODAY,
            suspend_cards=lambda ids: self._queue("suspend", ids, -1),
            unsuspend_cards=lambda ids: self._unsuspend(ids),
            bury_cards=lambda ids, manual: self._queue("bury", ids, -3, manual),
            reposition_new_cards=self._reposition,
        )
        self._fsrs = fsrs
        self._last_step = 0
        self._mids: dict[str, int] = {}
        self.models = types.SimpleNamespace(by_name=self._model)

    def add(self, *args: Any, **kwargs: Any) -> FakeCard:
        card = FakeCard(*args, col=self, **kwargs)
        self.cards[card.id] = card
        self._mids.setdefault(card._note_type, 5000 + len(self._mids))
        return card

    def _model(self, name: str) -> Optional[dict]:
        return {"id": self._mids[name], "name": name} if name in self._mids else None

    # --- reads ---------------------------------------------------------------------------
    def get_config(self, key: str, default: Any = None) -> Any:
        return self._fsrs if key == "fsrs" else default

    def get_card(self, cid: int) -> FakeCard:
        return self.cards[cid]

    def find_cards(self, query: str) -> list[int]:
        if query.startswith("note:"):
            # Anki's note: search is a glob: `_` is any one character, `*` any run.
            pattern = query[len('note:"') : -1].replace("_", "?")
            return [
                c.id
                for c in self.cards.values()
                if fnmatch.fnmatchcase(c._note_type, pattern)
            ]
        if query.startswith("mid:"):
            mid = int(query[4:])
            return [
                c.id for c in self.cards.values() if self._mids[c._note_type] == mid
            ]
        if query.startswith("nid:"):
            nid = int(query[4:])
            return [c.id for c in self.cards.values() if c.nid == nid]
        if query.startswith("has-cd:"):
            key = query[7:]
            return [c.id for c in self.cards.values() if key in c.custom()]
        raise AssertionError(f"unexpected search {query!r}")

    # --- writes --------------------------------------------------------------------------
    def update_cards(self, cards: list) -> None:
        self.calls.append(("update", sorted(c.id for c in cards)))

    def _queue(self, name: str, ids: list, queue: int, *extra: Any) -> None:
        self.calls.append((name, sorted(ids), *extra))
        for cid in ids:
            self.cards[cid].queue = queue

    def _unsuspend(self, ids: list) -> None:
        self.calls.append(("unsuspend", sorted(ids)))
        for cid in ids:
            self.cards[cid].queue = self.cards[cid].type

    def _reposition(self, ids: list, **options: Any) -> None:
        # Order kept: it is the order the cards are placed in. Like the backend, only a new
        # card moves, but every id takes a slot.
        self.calls.append(("to_front", list(ids), options))
        for slot, cid in enumerate(ids):
            if self.cards[cid].type == 0:
                self.cards[cid].due = options["starting_from"] + slot

    def add_custom_undo_entry(self, name: str) -> int:
        self.calls.append(("undo_entry", name))
        return 7

    def undo_status(self) -> Any:
        return types.SimpleNamespace(last_step=self._last_step)

    def answered(self, step: int = 42) -> int:
        """An answer just landed: it is the step on top of the undo stack."""
        self._last_step = step
        return step

    def merge_undo_entries(self, target: int) -> str:
        self.calls.append(("merge", target))
        return "changes"

    def names(self) -> list[str]:
        return [call[0] for call in self.calls]
