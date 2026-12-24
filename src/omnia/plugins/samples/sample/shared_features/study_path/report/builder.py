"""What the Study path map shows, built once per sweep: :class:`ReportBuilder` -> :class:`PathReport`.

Pure: no ``aqt``/``anki`` import.

The map is drawn from JSON (``PathReport.payload``): the today strip, the next unlock, the decks
view (``DeckLanes``: where to study, a card per group of decks, nested as deep as the decks go,
each with a lane learn -> practice -> mock and its due, new and locked cards), and the topics
view (what you know: the topic tree at any depth, each node's status, counts, the decks its
cards live in and what it opens next).
A topic's focus (its dependency flow and worked explanation, ``TopicFlow``; its steps in
teaching order, and why its locked notes wait) is asked for when it is picked
(``PathReport.steps``), from what was built here and kept in memory until the next sweep, so a
topic click costs no collection read.

Every number reflects the collection AFTER the sweep's plan: a card the plan locks counts as
waiting, one it releases as open.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.plugins.samples.sample.shared_features.study_path.decks import (
    SEPARATOR,
    DeckLayout,
    DeckOrganiser,
)
from omnia.plugins.samples.sample.shared_features.study_path.report.flow import (
    TopicFlow,
)
from omnia.plugins.samples.sample.shared_features.study_path.report.lanes import (
    ROLE_ORDER,
    DeckLanes,
    NoteRole,
)
from omnia.plugins.samples.sample.shared_features.study_path.report.notes import (
    NoteStates,
    state_of,
)
from omnia.plugins.samples.sample.shared_features.study_path.report.streak import (
    ReviewStreak,
    TodaySummary,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    LOCKED,
    DailyBudget,
    PathGate,
    PathPlan,
    PathSnapshot,
    Role,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import (
    TopicPath,
    TopicTree,
)

#: A note named in the drawer: its sort field, plain, cut to this many characters.
NOTE_TEXT = 80
#: At most this many steps and locked notes per topic drawer.
MAX_STEPS = 200
#: At most this many tag spellings the map lists as matching no lesson.
MAX_UNMATCHED = 6
#: At most this many deck groups a topic's row names.
MAX_DECKS = 4

_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"\s+")


def plain(text: str, limit: int = NOTE_TEXT) -> str:
    """A field's text as a line: markup dropped, entities read, cut at ``limit``."""
    line = _SPACE.sub(" ", html.unescape(_TAG.sub(" ", text))).strip()
    return line if len(line) <= limit else line[: limit - 1].rstrip() + "…"


@dataclass(frozen=True)
class PathReport:
    """One sweep's map: its payload, and each topic's drawer.

    Attributes:
        data: The map's JSON.
        drawers: Each topic's drawer JSON, by topic key.
        notes: Each gated note's state, by note id (:class:`~.notes.NoteStates`).
    """

    data: Mapping[str, Any]
    drawers: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    notes: Mapping[int, Mapping[str, Any]] = field(default_factory=dict)

    @classmethod
    def empty(cls, state: str, *, fsrs: bool = True) -> PathReport:
        """A map with nothing on it: ``off`` (the feature is off) or ``empty`` (no roles)."""
        return cls({"state": state, "fsrs": fsrs})

    def payload(self) -> dict[str, Any]:
        """The map's JSON (a copy)."""
        return dict(self.data)

    def knows(self, topic_key: str) -> bool:
        """Whether ``topic_key`` is a topic of this map."""
        return topic_key in self.drawers

    def steps(self, topic_key: str) -> Optional[dict[str, Any]]:
        """The drawer of topic ``topic_key``, or None for a key this map does not have."""
        drawer = self.drawers.get(topic_key)
        return dict(drawer) if drawer is not None else None

    def note_states(self, note_ids: Iterable[int]) -> dict[int, dict[str, Any]]:
        """The state of each of ``note_ids`` this map knows (a gated note's), by note id."""
        return {nid: dict(self.notes[nid]) for nid in note_ids if nid in self.notes}


class ReportBuilder:
    """Builds the map from one sweep's snapshot, gate and plan.

    Args:
        layout: The tracks and stage decks.
        prefix: The topic tag prefix (for the Browser searches the map offers).
    """

    def __init__(self, layout: DeckLayout, prefix: str = "topic") -> None:
        self._layout = layout
        self._prefix = prefix

    def build(
        self,
        snapshot: PathSnapshot,
        tree: TopicTree,
        gate: PathGate,
        plan: PathPlan,
        budgets: Mapping[Role, DailyBudget],
    ) -> PathReport:
        """The map after ``plan`` (``budgets`` already spent for it)."""
        notes = self._notes(snapshot, plan)
        today = TodaySummary(
            reviews=snapshot.reviews_today,
            streak=ReviewStreak.of(snapshot.review_days, snapshot.today),
            unlocked={
                role: (budget.used(snapshot.today), budget.cap)
                for role, budget in budgets.items()
            },
        )
        statuses = {node: gate.status(node).value for node in tree.nodes()}
        under = self._under(notes)
        data = {
            "state": "live",
            "fsrs": snapshot.fsrs,
            "today": today.payload(),
            "next": self._next_unlock(notes, tree, gate),
            "tracks": DeckLanes(self._layout).build(
                notes, self._layout.groups(snapshot.decks.values())
            ),
            "topics": self._topics(tree, gate, statuses, under),
            "outside": len(DeckOrganiser(self._layout).plan(snapshot).moves),
            "unmatched": self._unmatched(notes, gate),
            "opened": plan.opened,
            # 2: no card practices, so a Mock waits on the lessons (ADR-128).
            "stages": 3 if gate.mock_waits_on is Role.PRACTICE else 2,
            "rules": {
                "learnedShare": gate.rules.learned_share,
                "practicedShare": gate.rules.practiced_share,
                "learnDays": gate.rules.learn.stability_days,
                "practiceDays": gate.rules.practice.stability_days,
            },
        }
        flow = TopicFlow(tree, gate, notes)
        drawers = {
            node.key: {
                **self._drawer(node, under.get(node, []), tree, gate, statuses),
                "flow": flow.graph(node, under.get(node, [])),
                "explain": flow.explain(node, under.get(node, [])),
                "decks": _stage_decks(under.get(node, [])),
            }
            for node in tree.nodes()
        }
        return PathReport(data, drawers, NoteStates(snapshot, gate).build(notes))

    @staticmethod
    def _under(notes: list[NoteRole]) -> dict[TopicPath, list[NoteRole]]:
        """The notes each topic and group reaches."""
        under: dict[TopicPath, list[NoteRole]] = {}
        for note in notes:
            reached = {node for topic in note.topics for node in topic.ancestors()}
            for node in reached:
                under.setdefault(node, []).append(note)
        return under

    # --- notes -------------------------------------------------------------------------
    def _notes(self, snapshot: PathSnapshot, plan: PathPlan) -> list[NoteRole]:
        locked_now = set(plan.lock)
        let_go = set(plan.release) | set(plan.clear)
        found = []
        for note_id, cards in snapshot.notes().items():
            started = any(c.reps > 0 for c in cards)
            for role in ROLE_ORDER:
                mine = tuple(
                    c for c in cards if c.role is role and not c.set_aside_by_user
                )
                if not mine:
                    continue
                locked = any(
                    c.card_id in locked_now
                    or (c.mark == LOCKED and c.suspended and c.card_id not in let_go)
                    for c in mine
                )
                place = self._layout.place(snapshot.decks.get(mine[0].home_deck_id, ""))
                found.append(
                    NoteRole(
                        note_id=note_id,
                        role=role,
                        cards=mine,
                        locked=locked,
                        secure=all(c.secure for c in mine),
                        started=started,
                        position=min(
                            (float(c.position) for c in mine if c.position is not None),
                            default=float("inf"),
                        ),
                        text=plain(mine[0].sort_text),
                        topics=mine[0].topics,
                        group=place.group or "",
                        stage=place.stage,
                    )
                )
        return found

    # --- the topics view ---------------------------------------------------------------
    @staticmethod
    def _topics(
        tree: TopicTree,
        gate: PathGate,
        statuses: Mapping[TopicPath, str],
        under: Mapping[TopicPath, list[NoteRole]],
    ) -> list[dict[str, Any]]:
        nodes = []
        for node in tree.nodes():
            t = tree.tally(node)
            parent = node.parent
            mine = under.get(node, [])
            nodes.append(
                {
                    "key": node.key,
                    "label": node.label,
                    "depth": node.depth,
                    "parent": parent.key if parent is not None else "",
                    "status": statuses.get(node, "new"),
                    "learn": [t.learn_secure, t.learn_total],
                    "practice": [t.practice_secure, t.practice_total],
                    "mock": [t.mock_secure, t.mock_total],
                    "waiting": sum(n.locked for n in mine),
                    "decks": sorted({n.group for n in mine if n.group})[:MAX_DECKS],
                    "next": _opens_next(node, mine, gate),
                }
            )
        return nodes

    # --- what opens next ---------------------------------------------------------------
    def _next_unlock(
        self, notes: list[NoteRole], tree: TopicTree, gate: PathGate
    ) -> Optional[dict[str, Any]]:
        """The topic closest to opening something: the fewest cards still to secure, among
        topics that alone hold back at least one note."""
        opens: dict[tuple[TopicPath, Role], int] = {}
        for note in notes:
            if not note.role.gated or not note.locked:
                continue
            verdict = gate.verdict(note.topics, note.role)
            if len(verdict.missing) == 1:
                key = (verdict.missing[0], note.role)
                opens[key] = opens.get(key, 0) + 1
        if not opens:
            return None
        best = None
        for (topic, role), count in opens.items():
            secure, total, share = gate.gating(topic, role)
            needed = gate.deficit(topic, role)
            rank = (needed, -count, topic.key)
            if best is None or rank < best[0]:
                best = (rank, topic, role, count, secure, total, needed)
        assert best is not None
        _rank, topic, role, count, secure, total, needed = best
        source = gate.waits_on(role, topic)
        return {
            "key": topic.key,
            "label": topic.label,
            "role": role.value,
            "needed": needed,
            "opens": count,
            "secure": secure,
            "total": total,
            "target": gate.rules.needed(total, share),
            "query": self._query(topic, notes, source, not_secure=True),
        }

    def _unmatched(self, notes: list[NoteRole], gate: PathGate) -> list[str]:
        """Topic tags no lesson carries (usually spelled differently on the two note types)."""
        found: set[TopicPath] = set()
        for note in notes:
            if note.role.gated:
                found.update(gate.verdict(note.topics, note.role).unmatched)
        return [topic.key for topic in sorted(found)][:MAX_UNMATCHED]

    def _query(
        self,
        topic: TopicPath,
        notes: Iterable[NoteRole],
        role: Role,
        *,
        not_secure: bool = False,
        locked: bool = False,
    ) -> str:
        """A Browser search for ``topic``'s cards of ``role`` (its tag covers its subtopics)."""
        mids = sorted(
            {c.note_type_id for n in notes if n.role is role for c in n.cards}
        )
        parts = [f'"tag:{self._prefix}::{topic.key}"']
        if mids:
            parts.append("(" + " OR ".join(f"mid:{mid}" for mid in mids) + ")")
        if locked:
            parts.append("is:suspended has-cd:omsp")
        elif not_secure:
            parts.append("-is:suspended")
        return " ".join(parts)

    # --- the drawer --------------------------------------------------------------------
    def _drawer(
        self,
        node: TopicPath,
        notes: list[NoteRole],
        tree: TopicTree,
        gate: PathGate,
        statuses: Mapping[TopicPath, str],
    ) -> dict[str, Any]:
        ordered = sorted(
            notes,
            key=lambda n: (
                ROLE_ORDER.index(n.role),
                not n.started,
                n.position,
                n.note_id,
            ),
        )[:MAX_STEPS]
        current = next(
            ((n.note_id, n.role) for n in ordered if not n.secure and not n.locked),
            None,
        )
        t = tree.tally(node)
        return {
            "key": node.key,
            "label": node.label,
            "path": [part.label for part in reversed(node.ancestors())],
            "status": statuses.get(node, "new"),
            "rings": {
                "learn": [t.learn_secure, t.learn_total],
                "practice": [t.practice_secure, t.practice_total],
                "mock": [t.mock_secure, t.mock_total],
            },
            "steps": [
                {
                    "note": n.text,
                    "role": n.role.value,
                    "state": state_of(n),
                    "current": (n.note_id, n.role) == current,
                }
                for n in ordered
            ],
            "locked": [
                {
                    "note": n.text,
                    "role": n.role.value,
                    "missing": [
                        {
                            "label": topic.label,
                            "needed": gate.deficit(topic, n.role),
                        }
                        for topic in gate.verdict(n.topics, n.role).missing
                    ],
                }
                for n in ordered
                if n.locked
            ],
            "query": self._query(node, notes, Role.PRACTICE, locked=True),
            "mockQuery": self._query(node, notes, Role.MOCK, locked=True),
        }


def _opens_next(
    topic: TopicPath, notes: list[NoteRole], gate: PathGate
) -> Optional[dict[str, Any]]:
    """What ``topic`` opens next, how many more secure cards that takes and of which kind
    (``waitsOn``): its practice while it is not learned, its Mock cards once it is (while it is
    not learned, where its Mock waits on the lessons); None when nothing waits on it.
    """
    has = {
        role: any(n.role is role for n in notes) for role in (Role.PRACTICE, Role.MOCK)
    }
    if not gate.learned(topic) and has[Role.PRACTICE]:
        role = Role.PRACTICE
    elif not gate.ready(topic, Role.MOCK) and has[Role.MOCK]:
        role = Role.MOCK
    else:
        return None
    return {
        "role": role.value,
        "needed": gate.deficit(topic, role),
        "waiting": sum(n.locked for n in notes if n.role is role),
        "waitsOn": gate.waits_on(role, topic).value,
    }


def _stage_decks(notes: list[NoteRole]) -> list[dict[str, Any]]:
    """The stage decks ``notes`` live in, learn -> practice -> mock: each with its cards."""
    found: dict[tuple[int, str], int] = {}
    for note in notes:
        deck = SEPARATOR.join(part for part in (note.group, note.stage) if part)
        if deck:
            key = (ROLE_ORDER.index(note.role), deck)
            found[key] = found.get(key, 0) + len(note.cards)
    return [
        {"deck": deck, "role": ROLE_ORDER[order].value, "cards": count}
        for (order, deck), count in sorted(found.items())
    ]
