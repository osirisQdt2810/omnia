"""One topic's dependency flow and its worked explanation: :class:`TopicFlow`.

Pure: no ``aqt``/``anki`` import.

The topics view focuses one topic and draws what opens what, from the learner's own cards::

    learn: DNS basics  ──▶  "How does a lookup work?"  ──▶  Naming Mock  ──▶  Networking Mock
    learn: Caching     ──▶  "Why a TTL?"  (needs both)

Four columns, each left out when empty: the topics whose lessons gate the topic's interview
notes (the topic itself, and every other topic a multi-topic note needs), the topic's interview
notes (each with its cards in order, ✓ the secure ones), the Mock cards of its section (a Mock
tagged with the topic or any group of it below the track), and its track's Mock. An edge says
what waits for what: ``met`` once the topic is learned (practiced, for a Mock, or learned where
its Mock waits on the lessons, ADR-128), ``waiting`` before. Each node carries a state the page
colours: ``secure``, ``studying``, ``open``, ``locked`` or ``new``.

The layout is computed here, as Smart Notes' field graph is, so the page only draws: each node
has its pixel box, and ``bounds`` frames the whole.

:meth:`TopicFlow.explain` is the same chain in numbers, which the page words: how many more
lessons, at which bar, open how many interview notes, and which Mock opens after them.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from omnia.plugins.samples.sample.shared_features.study_path.report.lanes import (
    NoteRole,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import PathGate, Role
from omnia.plugins.samples.sample.shared_features.study_path.topics import (
    TopicPath,
    TopicTree,
)

#: At most this many nodes in one column; the rest are one "+N more" node.
MAX_COLUMN = 8
#: A node's box and the gaps between them, in the graph's pixels.
NODE_W = 196
NODE_H = 54
COLUMN_GAP = 64
ROW_GAP = 14
#: A note named in the flow: cut to this many characters.
NOTE_TEXT = 30

_LEARN, _PRACTICE, _MOCK, _TRACK = "learn", "practice", "mock", "track"


class TopicFlow:
    """Builds one topic's flow and explanation from a sweep's notes and gate.

    Args:
        tree: The topic tree.
        gate: The gate the sweep read the tree with.
        notes: Every note's cards of one role (the map's notes).
    """

    def __init__(self, tree: TopicTree, gate: PathGate, notes: Sequence[NoteRole]):
        self._tree = tree
        self._gate = gate
        self._notes = notes

    # --- the graph ---------------------------------------------------------------------
    def graph(self, topic: TopicPath, under: Sequence[NoteRole]) -> dict[str, Any]:
        """The flow of ``topic`` (``under``: the notes its tag reaches)."""
        practice = sorted((n for n in under if n.role is Role.PRACTICE), key=_order)
        shown = practice[:MAX_COLUMN]
        learns = self._learn_topics(topic, shown)
        section, track = self._mocks(topic)
        columns: list[list[dict[str, Any]]] = [
            [self._learn_node(t) for t in learns],
            [self._note_node(n) for n in shown] + _more(len(practice) - len(shown)),
            [self._note_node(n, kind=_MOCK) for n in section[:3]],
            [self._note_node(n, kind=_TRACK) for n in track[:3]],
        ]
        edges = self._edges(learns, shown, section[:3], track[:3])
        nodes, bounds = _laid_out([column for column in columns if column])
        return {"topic": topic.key, "nodes": nodes, "edges": edges, "bounds": bounds}

    def _learn_topics(
        self, topic: TopicPath, shown: Sequence[NoteRole]
    ) -> list[TopicPath]:
        """The topics whose lessons gate the notes shown: ``topic`` first when it has lessons
        of its own, then each other topic a note needs; a group with no note shown, its
        children."""
        found: list[TopicPath] = []
        if self._tree.tally(topic).learn_total and not self._tree.children(topic):
            found.append(topic)
        for note in shown:
            found.extend(t for t in sorted(note.topics) if t not in found)
        if not found:
            found = [
                kid
                for kid in self._tree.children(topic)
                if self._tree.tally(kid).learn_total
            ] or [topic]
        return found[:MAX_COLUMN]

    def _mocks(self, topic: TopicPath) -> tuple[list[NoteRole], list[NoteRole]]:
        """The Mock notes of ``topic``'s section (below its track), and of its track."""
        track = topic.ancestors()[-1]
        section: list[NoteRole] = []
        whole: list[NoteRole] = []
        for note in self._notes:
            if note.role is not Role.MOCK:
                continue
            for tagged in note.topics:
                if tagged == track and topic != track:
                    whole.append(note)
                    break
                if tagged.contains(topic) or topic.contains(tagged):
                    section.append(note)
                    break
        return sorted(section, key=_order), sorted(whole, key=_order)

    def _learn_node(self, topic: TopicPath) -> dict[str, Any]:
        tally = self._tree.tally(topic)
        if self._gate.learned(topic):
            state = "secure"
        elif tally.learn_started:
            state = "studying"
        else:
            state = "new"
        return {
            "id": f"{_LEARN}:{topic.key}",
            "kind": _LEARN,
            "topic": topic.key,
            "label": topic.label,
            "secure": tally.learn_secure,
            "total": tally.learn_total,
            "state": state,
        }

    @staticmethod
    def _note_node(note: NoteRole, kind: str = _PRACTICE) -> dict[str, Any]:
        cards = sorted(note.cards, key=lambda c: c.ord)
        if note.secure:
            state = "secure"
        elif note.locked:
            state = "locked"
        else:
            state = "studying" if note.started else "open"
        return {
            "id": f"note:{note.note_id}:{note.role.value}",
            "kind": kind,
            "label": _cut(note.text),
            "cards": [
                {"name": c.template or str(c.ord + 1), "secure": c.secure}
                for c in cards
            ],
            "topics": sorted(t.key for t in note.topics),
            "state": state,
        }

    def _edges(
        self,
        learns: Sequence[TopicPath],
        shown: Sequence[NoteRole],
        section: Sequence[NoteRole],
        track: Sequence[NoteRole],
    ) -> list[dict[str, str]]:
        edges: list[dict[str, str]] = []
        for note in shown:
            for topic in sorted(note.topics):
                if topic in learns:
                    edges.append(
                        self._edge(f"{_LEARN}:{topic.key}", note, learned=topic)
                    )
        sources = shown or []
        for mock in section:
            feeding = [n for n in sources if _feeds(n, mock)]
            if feeding:
                edges.extend(self._edge(_id(n), mock, practiced=mock) for n in feeding)
            else:
                edges.extend(
                    self._edge(f"{_LEARN}:{t.key}", mock, practiced=mock)
                    for t in learns
                )
        for mock in track:
            before = [_id(n) for n in (section or sources)] or [
                f"{_LEARN}:{t.key}" for t in learns
            ]
            edges.extend(self._edge(src, mock, practiced=mock) for src in before)
        return edges

    def _edge(
        self,
        src: str,
        dst: NoteRole,
        *,
        learned: TopicPath | None = None,
        practiced: NoteRole | None = None,
    ) -> dict[str, str]:
        if learned is not None:
            met = self._gate.learned(learned)
        else:
            assert practiced is not None
            met = all(self._gate.ready(t, Role.MOCK) for t in practiced.topics)
        return {"src": src, "dst": _id(dst), "state": "met" if met else "waiting"}

    # --- the explanation ---------------------------------------------------------------
    def explain(self, topic: TopicPath, under: Sequence[NoteRole]) -> dict[str, Any]:
        """``topic``'s chain in numbers: its lessons, the notes they open, then its Mocks.

        Each block reads its own cards (the lessons, the practice cards), whatever a Mock waits
        on; a Mock line says what it waits on (``waitsOn``).
        """
        rules = self._gate.rules
        secure, total, share = self._gate.counts(topic, Role.LEARN)
        practice = [n for n in under if n.role is Role.PRACTICE]
        p_secure, p_total, p_share = self._gate.counts(topic, Role.PRACTICE)
        section, track = self._mocks(topic)
        return {
            "label": topic.label,
            "learn": {
                "secure": secure,
                "total": total,
                "target": rules.needed(total, share),
                "needed": self._gate.shortfall(topic, Role.LEARN),
                "share": share,
                "days": rules.learn.stability_days,
                "recall": rules.learn.retrievability,
                "done": self._gate.learned(topic),
            },
            "practice": {
                "notes": len(practice),
                "waiting": sum(n.locked for n in practice),
                "secure": p_secure,
                "total": p_total,
                "target": rules.needed(p_total, p_share),
                "needed": self._gate.shortfall(topic, Role.PRACTICE),
                "share": p_share,
                "days": rules.practice.stability_days,
                "done": self._gate.practiced(topic),
            },
            "mock": _mock_line(section, self._gate),
            "trackMock": _mock_line(track, self._gate),
        }


def _order(note: NoteRole) -> tuple[float, int]:
    """Teaching order: the new-card queue's, then the note's age."""
    return (note.position, note.note_id)


def _feeds(note: NoteRole, mock: NoteRole) -> bool:
    """Whether ``mock`` waits for ``note``'s topics (it is tagged with them or a group)."""
    return any(m.contains(t) for m in mock.topics for t in note.topics)


def _mock_line(mocks: Sequence[NoteRole], gate: PathGate) -> dict[str, Any] | None:
    """A Mock column as the explanation names it: the group it is tagged with, how many, and
    what it waits on there (``learn`` or ``practice``)."""
    if not mocks:
        return None
    topic = min(t for n in mocks for t in n.topics)
    return {
        "label": topic.label,
        "count": len(mocks),
        "open": sum(not n.locked for n in mocks),
        "waitsOn": gate.waits_on(Role.MOCK, topic).value,
    }


def _id(note: NoteRole) -> str:
    return f"note:{note.note_id}:{note.role.value}"


def _cut(text: str) -> str:
    return text if len(text) <= NOTE_TEXT else text[: NOTE_TEXT - 1].rstrip() + "…"


def _more(count: int) -> list[dict[str, Any]]:
    """The node that stands for ``count`` notes not drawn (none for none)."""
    if count <= 0:
        return []
    return [{"id": "more", "kind": "more", "count": count, "state": "new"}]


def _laid_out(
    columns: Iterable[list[dict[str, Any]]],
) -> tuple[list[dict[str, Any]], Mapping[str, int]]:
    """Each node with its box: one column each, every column centred on the tallest."""
    columns = list(columns)
    tallest = max((len(c) for c in columns), default=0)
    height = tallest * NODE_H + max(tallest - 1, 0) * ROW_GAP
    nodes = []
    for index, column in enumerate(columns):
        own = len(column) * NODE_H + (len(column) - 1) * ROW_GAP
        top = (height - own) // 2
        for row, node in enumerate(column):
            nodes.append(
                {
                    **node,
                    "x": index * (NODE_W + COLUMN_GAP),
                    "y": top + row * (NODE_H + ROW_GAP),
                    "w": NODE_W,
                    "h": NODE_H,
                }
            )
    width = len(columns) * NODE_W + max(len(columns) - 1, 0) * COLUMN_GAP
    return nodes, {"width": width, "height": height}
