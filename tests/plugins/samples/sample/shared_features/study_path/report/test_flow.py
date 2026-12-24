"""One topic's dependency flow and worked explanation (``report/flow.py``)."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.study_path.report.flow import (
    MAX_COLUMN,
    TopicFlow,
)
from omnia.plugins.samples.sample.shared_features.study_path.report.lanes import (
    NoteRole,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import PathGate, Role
from omnia.plugins.samples.sample.shared_features.study_path.topics import (
    TopicPath,
    TopicTree,
)
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import (
    RULES,
    card,
)

TRACK = TopicPath.of("net")
SECTION = TopicPath.of("net", "naming")
DNS = TopicPath.of("net", "naming", "dns")
_IDS = iter(range(1, 10_000))


def _note(role: Role, topic: TopicPath, *, secure=False, locked=False) -> NoteRole:
    note_id = next(_IDS)
    cards = (card(role, note=note_id, topics=frozenset({topic}), secure=secure),)
    return NoteRole(
        note_id=note_id,
        role=role,
        cards=cards,
        locked=locked,
        secure=secure,
        started=secure,
        position=float(note_id),
        text=f"Note {note_id}",
        topics=frozenset({topic}),
        group="",
    )


def _flow(notes: list[NoteRole], mock_waits_on: Role = Role.PRACTICE) -> TopicFlow:
    tree = TopicTree()
    for note in notes:
        for c in note.cards:
            tree.add(c.topics, c.role.value, secure=c.secure, started=c.secure)
    return TopicFlow(tree, PathGate(tree, RULES, mock_waits_on=mock_waits_on), notes)


def _under(notes: list[NoteRole], topic: TopicPath) -> list[NoteRole]:
    return [n for n in notes if any(topic.contains(t) for t in n.topics)]


class TestTheColumns:
    def test_lessons_notes_the_sections_mock_then_the_tracks(self):
        notes = [
            *[_note(Role.LEARN, DNS, secure=True) for _ in range(10)],
            _note(Role.PRACTICE, DNS),
            _note(Role.MOCK, SECTION, locked=True),
            _note(Role.MOCK, TRACK, locked=True),
        ]

        graph = _flow(notes).graph(DNS, _under(notes, DNS))

        kinds = [n["kind"] for n in graph["nodes"]]
        assert kinds == ["learn", "practice", "mock", "track"]
        by_kind = {n["kind"]: n for n in graph["nodes"]}
        assert by_kind["learn"]["state"] == "secure"
        # Each column right of the one before it.
        xs = [n["x"] for n in graph["nodes"]]
        assert xs == sorted(xs) and len(set(xs)) == 4
        edges = {(e["src"], e["dst"]) for e in graph["edges"]}
        assert (by_kind["practice"]["id"], by_kind["mock"]["id"]) in edges
        assert (by_kind["mock"]["id"], by_kind["track"]["id"]) in edges

    def test_too_many_notes_end_in_one_more_node(self):
        notes = [
            _note(Role.LEARN, DNS),
            *[_note(Role.PRACTICE, DNS) for _ in range(MAX_COLUMN + 3)],
        ]

        graph = _flow(notes).graph(DNS, _under(notes, DNS))

        more = [n for n in graph["nodes"] if n["kind"] == "more"]
        assert [n["count"] for n in more] == [3]

    def test_a_section_with_no_note_shows_its_techniques_lessons(self):
        notes = [_note(Role.LEARN, DNS)]

        graph = _flow(notes).graph(SECTION, _under(notes, SECTION))

        assert [n["topic"] for n in graph["nodes"]] == ["net::naming::dns"]


class TestTheExplanation:
    def test_it_names_the_sections_mock(self):
        notes = [
            *[_note(Role.LEARN, DNS) for _ in range(10)],
            _note(Role.PRACTICE, DNS, locked=True),
            _note(Role.MOCK, SECTION, locked=True),
        ]

        explain = _flow(notes).explain(DNS, _under(notes, DNS))

        assert explain["learn"]["needed"] == 9
        assert explain["mock"] == {
            "label": "naming",
            "count": 1,
            "open": 0,
            "waitsOn": "practice",
        }
        assert explain["trackMock"] is None

    def test_the_practice_block_counts_practice_cards_on_a_two_stage_path(self):
        notes = [
            *[_note(Role.LEARN, DNS, secure=i < 5) for i in range(10)],
            _note(Role.MOCK, SECTION, locked=True),
        ]

        explain = _flow(notes, Role.LEARN).explain(DNS, _under(notes, DNS))

        assert (explain["learn"]["total"], explain["learn"]["needed"]) == (10, 4)
        practice = explain["practice"]
        assert (practice["secure"], practice["total"], practice["needed"]) == (0, 0, 0)
        assert practice["share"] == RULES.practiced_share
        assert explain["mock"]["waitsOn"] == "learn"
