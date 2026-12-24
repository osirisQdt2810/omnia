"""Cards, snapshots and a collection just real enough for Study Path's tests (no Anki).

:func:`card` builds a :class:`PathCard` for the pure rules; :class:`FakePathCollection` answers
the SQL, searches and writes the sweep glue makes, recording every write.
"""

from __future__ import annotations

import itertools
import json
import types
from typing import Any, Optional

from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    PathCard,
    PathThresholds,
    Role,
    SecureBar,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath

TODAY = 200
CUTOFF = 1_800_000_000
RULES = PathThresholds(
    learn=SecureBar(3.0, 0.85),
    practice=SecureBar(7.0, 0.85),
    learned_share=0.9,
    practiced_share=0.9,
)
RAG = TopicPath.of("llm", "rag")
EVAL = TopicPath.of("llm", "eval")
_IDS = itertools.count(10_000)


def card(
    role: Role = Role.PRACTICE,
    *,
    note: int = 1,
    topics: frozenset[TopicPath] = frozenset({RAG}),
    **state: Any,
) -> PathCard:
    """A card of ``role`` on ``note`` tagged ``topics`` (new and available by default)."""
    state.setdefault("card_id", next(_IDS))
    return PathCard(note_id=note, role=role, topics=topics, **state)


class FakeCard:
    """The attributes ``anki_compat``'s card helpers read and write."""

    def __init__(self, row: dict[str, Any]) -> None:
        self.id = row["id"]
        self.nid = row["nid"]
        self.queue = row["queue"]
        self.type = row["type"]
        self.custom_data = row["data_cd"]


class _Db:
    def __init__(self, col: FakePathCollection) -> None:
        self._col = col

    def all(self, sql: str, *args: Any) -> list[tuple]:
        if "from cards c join notes n" in sql:
            mids = set(args)
            return [
                (
                    r["id"],
                    r["nid"],
                    r["ord"],
                    r["did"],
                    r["odid"],
                    r["type"],
                    r["queue"],
                    r["reps"],
                    r["due"],
                    self._col.data_of(r),
                    r["mid"],
                    r["tags"],
                    r["sfld"],
                )
                for r in self._col.rows.values()
                if r["mid"] in mids
            ]
        if "from cards where id in" in sql:
            ids = {int(i) for i in sql.split("(")[1].split(")")[0].split(",")}
            return [
                (r["id"], r["nid"], r["queue"], r["type"], self._col.data_of(r))
                for r in self._col.rows.values()
                if r["id"] in ids
            ]
        raise AssertionError(f"unexpected SQL {sql!r}")

    def list(self, sql: str, *args: Any) -> list[int]:
        return list(self._col.review_days_ago)

    def scalar(self, sql: str, *args: Any) -> int:
        return self._col.reviews_today


class FakePathCollection:
    """Cards by id, note types, decks, the secure search and the write calls, all recorded."""

    def __init__(self, *, fsrs: bool = True) -> None:
        self.rows: dict[int, dict[str, Any]] = {}
        self.calls: list[tuple] = []
        self.secure: set[int] = set()
        self.review_days_ago: list[int] = []
        self.reviews_today = 0
        self.decks_by_id: dict[int, str] = {1: "Default"}
        self.presets: dict[int, str] = {1: "Default"}
        self.filtered: set[int] = set()
        self._fsrs = fsrs
        self._models: dict[str, dict[str, Any]] = {}
        self._last_step = 0
        self.db = _Db(self)
        self.sched = types.SimpleNamespace(
            today=TODAY,
            day_cutoff=CUTOFF,
            suspend_cards=lambda ids: self._queue("suspend", ids, -1),
            unsuspend_cards=self._unsuspend,
            reposition_new_cards=self._reposition,
            deck_due_tree=self._deck_tree,
        )
        self.models = types.SimpleNamespace(by_name=self._models.get)
        self.decks = types.SimpleNamespace(
            all_names_and_ids=lambda: [
                types.SimpleNamespace(id=i, name=n) for i, n in self.decks_by_id.items()
            ],
            config_dict_for_deck_id=lambda did: (
                {"dyn": 1}
                if did in self.filtered
                else {"name": self.presets.get(did, "Default")}
            ),
        )

    # --- building --------------------------------------------------------------------
    def add_model(self, name: str, templates: list[str]) -> int:
        mid = 5000 + len(self._models)
        self._models[name] = {
            "id": mid,
            "name": name,
            "tmpls": [{"name": t, "ord": i} for i, t in enumerate(templates)],
        }
        return mid

    def add_deck(
        self, name: str, *, preset: str = "Default", filtered: bool = False
    ) -> int:
        did = 100 + len(self.decks_by_id)
        self.decks_by_id[did] = name
        self.presets[did] = preset
        if filtered:
            self.filtered.add(did)
        return did

    def add(
        self,
        cid: int,
        nid: int,
        model: str,
        ord_: int = 0,
        *,
        tags: str = "topic::llm::rag",
        ctype: int = 0,
        queue: Optional[int] = None,
        reps: int = 0,
        due: int = 0,
        custom: Optional[dict] = None,
        did: int = 1,
        odid: int = 0,
        sfld: str = "",
    ) -> dict[str, Any]:
        row = {
            "id": cid,
            "nid": nid,
            "ord": ord_,
            "did": did,
            "odid": odid,
            "type": ctype,
            "queue": ctype if queue is None else queue,
            "reps": reps,
            "due": due,
            "data_cd": json.dumps(custom, separators=(",", ":")) if custom else "",
            "mid": self._models[model]["id"],
            "tags": f" {tags} ",
            "sfld": sfld or f"note {nid}",
        }
        self.rows[cid] = row
        return row

    @staticmethod
    def data_of(row: dict[str, Any]) -> str:
        return json.dumps({"cd": row["data_cd"]}) if row["data_cd"] else "{}"

    def custom(self, cid: int) -> dict:
        raw = self.rows[cid]["data_cd"]
        return json.loads(raw) if raw else {}

    def queue_of(self, cid: int) -> int:
        return self.rows[cid]["queue"]

    def answered(self, step: int = 42) -> int:
        self._last_step = step
        return step

    def names(self) -> list[str]:
        return [call[0] for call in self.calls]

    # --- reads -----------------------------------------------------------------------
    def get_config(self, key: str, default: Any = None) -> Any:
        return self._fsrs if key == "fsrs" else default

    def find_cards(self, query: str) -> list[int]:
        if query.startswith("has-cd:"):
            key = query[len("has-cd:") :]
            return [cid for cid in self.rows if key in self.custom(cid)]
        if "prop:" in query:
            self.calls.append(("search", query))
            return sorted(self.secure)
        raise AssertionError(f"unexpected search {query!r}")

    def get_card(self, cid: int) -> FakeCard:
        return FakeCard(self.rows[cid])

    def _deck_tree(self) -> Any:
        root = types.SimpleNamespace(children=[])
        nodes = {"": root}
        for did, name in sorted(self.decks_by_id.items(), key=lambda kv: kv[1]):
            parts = name.split("::")
            for depth in range(1, len(parts) + 1):
                path = "::".join(parts[:depth])
                if path in nodes:
                    continue
                node = types.SimpleNamespace(
                    name=parts[depth - 1],
                    deck_id=did if path == name else 0,
                    children=[],
                    new_count=0,
                    learn_count=0,
                    review_count=0,
                    total_including_children=0,
                    filtered=did in self.filtered and path == name,
                )
                nodes["::".join(parts[: depth - 1])].children.append(node)
                nodes[path] = node
        return root

    # --- writes ----------------------------------------------------------------------
    def update_cards(self, cards: list) -> None:
        self.calls.append(("update", sorted(c.id for c in cards)))
        for card_obj in cards:
            self.rows[card_obj.id]["data_cd"] = card_obj.custom_data

    def _queue(self, name: str, ids: list, queue: int) -> None:
        self.calls.append((name, sorted(ids)))
        for cid in ids:
            self.rows[cid]["queue"] = queue

    def _unsuspend(self, ids: list) -> None:
        self.calls.append(("unsuspend", sorted(ids)))
        for cid in ids:
            self.rows[cid]["queue"] = self.rows[cid]["type"]

    def _reposition(self, ids: list, **options: Any) -> None:
        self.calls.append(("to_front", list(ids)))
        for slot, cid in enumerate(ids):
            self.rows[cid]["due"] = options["starting_from"] + slot

    def add_custom_undo_entry(self, name: str) -> int:
        self.calls.append(("undo_entry", name))
        return 7

    def undo_status(self) -> Any:
        return types.SimpleNamespace(last_step=self._last_step)

    def merge_undo_entries(self, target: int) -> str:
        self.calls.append(("merge", target))
        return "changes"
