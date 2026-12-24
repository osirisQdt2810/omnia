"""The decks view, nested as deep as the deck groups go."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.study_path.decks import DeckLayout
from omnia.plugins.samples.sample.shared_features.study_path.report.lanes import (
    DeckLanes,
    NoteRole,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import Role
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import card

STAGES = {Role.LEARN: "1 Learn", Role.PRACTICE: "2 Interview", Role.MOCK: "3 Mock"}
CHUNKING = TopicPath.of("serving", "rag", "chunking")


def _note(
    role: Role,
    group: str,
    *,
    secure: bool = False,
    locked=False,
    stage: str = "",
    **state,
):
    cards = (card(role, topics=frozenset({CHUNKING}), secure=secure, **state),)
    return NoteRole(
        note_id=cards[0].card_id,
        role=role,
        cards=cards,
        locked=locked,
        secure=secure,
        started=secure,
        position=0.0,
        text="",
        topics=frozenset({CHUNKING}),
        group=group,
        stage=stage,
    )


def _lanes(notes, groups, tracks_deck: str = "Interview"):
    layout = DeckLayout(tracks_deck, STAGES, "9 Track Mock")
    return DeckLanes(layout).build(notes, groups)


class TestNesting:
    def test_track_section_and_stages(self):
        rag = "Interview::01 Serving::02 RAG"
        batching = "Interview::01 Serving::03 Batching"
        track = "Interview::01 Serving"
        notes = [
            _note(Role.LEARN, rag, secure=True),
            _note(Role.LEARN, rag),
            _note(Role.PRACTICE, rag, locked=True),
            _note(Role.LEARN, batching, secure=True),
            _note(Role.MOCK, track, locked=True, stage="9 Track Mock"),
        ]

        (serving,) = _lanes(notes, {track, rag, batching})

        assert serving["name"] == "01 Serving"
        assert [s["label"] for s in serving["stages"]] == ["9 Track Mock"]
        assert [g["name"] for g in serving["groups"]] == ["02 RAG", "03 Batching"]
        rag_card = serving["groups"][0]
        assert [s["label"] for s in rag_card["stages"]] == ["1 Learn", "2 Interview"]
        assert rag_card["stages"][1]["waiting"] == 1
        # The ring rolls up everything under it: 2 of 5 cards secure.
        assert (serving["secure"], serving["total"], serving["progress"]) == (2, 5, 0.4)

    def test_a_group_with_no_notes_of_its_own_still_holds_its_sections(self):
        section = "Interview::01 Serving::02 RAG"
        track = "Interview::01 Serving"

        (serving,) = _lanes([_note(Role.LEARN, section)], {track, section})

        assert (serving["path"], serving["stages"]) == (track, [])
        assert [g["path"] for g in serving["groups"]] == [section]

    def test_five_levels_nest_five_cards(self):
        groups = {"A::B", "A::B::C", "A::B::C::D", "A::B::C::D::E"}

        (top,) = _lanes([_note(Role.LEARN, "A::B::C::D::E")], groups, tracks_deck="")

        depth, node = 1, top
        while node["groups"]:
            node, depth = node["groups"][0], depth + 1
        assert (top["path"], node["path"], depth) == ("A::B", "A::B::C::D::E", 4)

    def test_cards_in_no_group_come_last(self):
        cards = _lanes(
            [_note(Role.LEARN, ""), _note(Role.LEARN, "Interview::T")], {"Interview::T"}
        )

        assert [c["path"] for c in cards] == ["Interview::T", ""]


class TestWhereToStudy:
    """Each stage deck and group says what is due, new and locked: where to study today."""

    def test_a_stage_counts_its_due_new_and_locked_cards(self):
        rag = "Interview::01 Serving::02 RAG"
        notes = [
            _note(Role.LEARN, rag, ctype=2, queue=2, due_today=True),
            _note(Role.LEARN, rag),
            _note(Role.LEARN, rag, ctype=2, queue=2),
            _note(Role.PRACTICE, rag, locked=True, queue=-1),
        ]

        (serving,) = _lanes(notes, {"Interview::01 Serving", rag})

        learn, practice = serving["groups"][0]["stages"]
        assert (learn["due"], learn["new"], learn["locked"]) == (1, 1, 0)
        assert (practice["due"], practice["new"], practice["locked"]) == (0, 0, 1)
        assert learn["deck"] == f"{rag}::1 Learn"
        # The group rolls them up, its sections' included.
        assert (serving["due"], serving["new"], serving["locked"]) == (1, 1, 1)

    def test_a_card_the_learner_suspended_counts_nowhere(self):
        rag = "Interview::01 Serving::02 RAG"

        (serving,) = _lanes([_note(Role.LEARN, rag, queue=-1)], {rag})

        assert (serving["due"], serving["new"], serving["locked"]) == (0, 0, 0)

    def test_no_topic_is_listed_on_a_stage(self):
        rag = "Interview::01 Serving::02 RAG"

        (serving,) = _lanes([_note(Role.LEARN, rag)], {rag})

        assert "topics" not in serving["stages"][0]
