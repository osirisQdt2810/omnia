"""The map's JSON: tracks and stages, the topic tree, the next unlock, the drawers."""

from __future__ import annotations

import json

import pytest

from omnia.plugins.samples.sample.shared_features.study_path.decks import DeckLayout
from omnia.plugins.samples.sample.shared_features.study_path.report import (
    PathReport,
    ReportBuilder,
)
from omnia.plugins.samples.sample.shared_features.study_path.report.builder import plain
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    LOCKED,
    MARK_KEY,
    DailyBudget,
    PathCard,
    PathGate,
    PathPlan,
    PathSnapshot,
    Role,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicTree
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import (
    EVAL,
    RAG,
    RULES,
    card,
)

STAGES = {Role.LEARN: "1 Learn", Role.PRACTICE: "2 Practice", Role.MOCK: "3 Mock"}
DECKS = {
    1: "Default",
    3: "Prep::Serving::1 Learn",
    4: "Prep::Serving::2 Practice",
    5: "Prep::Behavioral::2 Practice",
}


def _lessons(secure: int, total: int, topic=RAG, note0=900) -> list[PathCard]:
    return [
        card(
            Role.LEARN,
            note=note0 + i,
            topics=frozenset({topic}),
            ctype=2 if i < secure else 0,
            secure=i < secure,
            reps=int(i < secure),
            home_deck_id=3,
            note_type_id=10,
            sort_text=f"<b>Lesson</b> {i}",
        )
        for i in range(total)
    ]


def _report(cards, plan=None) -> PathReport:
    snapshot = PathSnapshot(
        cards=tuple(cards),
        decks=DECKS,
        today=200,
        review_days=frozenset({199, 200}),
        reviews_today=5,
    )
    tree = TopicTree()
    for c in snapshot.cards:
        tree.add(c.topics, c.role.value, secure=c.secure, started=c.reps > 0)
    budgets = {Role.PRACTICE: DailyBudget(3, 200, 1), Role.MOCK: DailyBudget(1)}
    return ReportBuilder(DeckLayout("", STAGES)).build(
        snapshot, tree, PathGate(tree, RULES), plan or PathPlan(), budgets
    )


def _locked(note: int, topics=frozenset({RAG}), deck: int = 4, **kw) -> PathCard:
    return card(
        Role.PRACTICE,
        note=note,
        topics=topics,
        queue=-1,
        custom={MARK_KEY: LOCKED},
        home_deck_id=deck,
        note_type_id=20,
        **kw,
    )


class TestPayload:
    def test_is_json_and_live(self):
        payload = _report([*_lessons(5, 10), _locked(1)]).payload()

        assert json.loads(json.dumps(payload))["state"] == "live"
        assert payload["today"] == {
            "reviews": 5,
            "streak": {"days": 2, "active": True},
            "unlocked": {"practice": [1, 3], "mock": [0, 1]},
        }

    def test_tracks_group_stages_and_where_to_study(self):
        payload = _report([*_lessons(5, 10), _locked(1), _locked(2, deck=5)]).payload()

        serving, behavioral = (
            next(t for t in payload["tracks"] if t["name"] == name)
            for name in ("Serving", "Behavioral")
        )
        assert [s["role"] for s in serving["stages"]] == ["learn", "practice"]
        learn, practice = serving["stages"]
        assert (learn["notes"], learn["secure"], learn["total"]) == (10, 5, 10)
        assert (practice["open"], practice["waiting"]) == (0, 1)
        assert (practice["locked"], practice["deck"]) == (
            1,
            "Prep::Serving::2 Practice",
        )
        # A behavioral track with no lessons draws no Learn stage.
        assert [s["role"] for s in behavioral["stages"]] == ["practice"]

    def test_cards_outside_every_track_are_their_own_group(self):
        payload = _report([card(Role.LEARN, home_deck_id=1)]).payload()

        assert payload["tracks"][0]["path"] == ""

    def test_the_plan_is_counted_as_written(self):
        fresh = card(Role.PRACTICE, note=1, home_deck_id=4)
        plan = PathPlan(lock=[fresh.card_id])

        payload = _report([*_lessons(2, 10), fresh], plan).payload()

        practice = payload["tracks"][0]["stages"][1]
        assert practice["waiting"] == 1

    def test_the_topic_tree(self):
        payload = _report([*_lessons(9, 10), _locked(1)]).payload()

        by_key = {n["key"]: n for n in payload["topics"]}
        assert by_key["llm"]["depth"] == 1 and by_key["llm::rag"]["parent"] == "llm"
        assert by_key["llm::rag"]["status"] == "learned"
        assert by_key["llm::rag"]["learn"] == [9, 10]
        assert by_key["llm::rag"]["waiting"] == 1


class TestTheTopicsView:
    """What you know: each topic's status, the decks its cards live in, what it opens next."""

    def test_a_topic_says_where_its_cards_live(self):
        payload = _report([*_lessons(9, 10), _locked(1)]).payload()

        rag = next(n for n in payload["topics"] if n["key"] == "llm::rag")
        assert rag["decks"] == ["Prep::Serving"]

    def test_a_topic_not_learned_opens_its_practice_next(self):
        payload = _report([*_lessons(5, 10), _locked(1), _locked(2)]).payload()

        rag = next(n for n in payload["topics"] if n["key"] == "llm::rag")
        assert rag["next"] == {
            "role": "practice",
            "needed": 4,
            "waiting": 2,
            "waitsOn": "learn",
        }

    def test_a_learned_topic_with_no_mock_opens_nothing_more(self):
        payload = _report([*_lessons(9, 10), _locked(1)]).payload()

        rag = next(n for n in payload["topics"] if n["key"] == "llm::rag")
        assert rag["next"] is None

    def test_the_decks_view_and_the_topics_view_differ(self):
        payload = _report([*_lessons(9, 10), _locked(1)]).payload()

        stage = payload["tracks"][0]["stages"][0]
        topic = payload["topics"][0]
        assert {"due", "new", "locked", "deck"} <= set(stage)
        assert {"status", "next", "decks"} <= set(topic)
        assert "status" not in stage and "due" not in topic


class TestTheFocus:
    """A topic picked in the topics view: its flow, its worked explanation, its decks."""

    def test_the_flow_runs_lessons_to_notes_with_their_cards(self):
        report = _report(
            [
                *_lessons(5, 10),
                _locked(1, sort_text="Walk me through it", template="Ask"),
            ]
        )

        flow = report.steps("llm::rag")["flow"]

        kinds = [n["kind"] for n in flow["nodes"]]
        assert kinds == ["learn", "practice"]
        learn, note = flow["nodes"]
        assert (learn["secure"], learn["total"], learn["state"]) == (5, 10, "studying")
        assert (note["label"], note["state"]) == ("Walk me through it", "locked")
        assert note["cards"] == [{"name": "Ask", "secure": False}]
        assert flow["edges"] == [
            {"src": "learn:llm::rag", "dst": note["id"], "state": "waiting"}
        ]
        assert note["x"] > learn["x"] and flow["bounds"]["width"] > 0

    def test_a_note_needing_two_topics_draws_an_edge_from_each(self):
        both = frozenset({RAG, EVAL})
        report = _report(
            [
                *_lessons(9, 10, topic=RAG),
                *_lessons(2, 10, topic=EVAL, note0=800),
                _locked(1, topics=both),
            ]
        )

        flow = report.steps("llm::rag")["flow"]

        assert sorted((e["src"], e["state"]) for e in flow["edges"]) == [
            ("learn:llm::eval", "waiting"),
            ("learn:llm::rag", "met"),
        ]

    def test_the_section_and_track_mocks_follow(self):
        section = frozenset({RAG.parent}) if RAG.parent else frozenset()
        mock = card(
            Role.MOCK,
            note=7,
            topics=section,
            queue=-1,
            custom={MARK_KEY: LOCKED},
            home_deck_id=4,
            sort_text="Mock interview",
        )
        report = _report([*_lessons(9, 10), _locked(1), mock])

        flow = report.steps("llm::rag")["flow"]

        # ``llm`` is the track: a Mock tagged with it is the track's.
        assert [n["kind"] for n in flow["nodes"]][-1] == "track"

    def test_the_worked_explanation_counts_the_chain(self):
        report = _report([*_lessons(5, 10), _locked(1), _locked(2)])

        explain = report.steps("llm::rag")["explain"]

        assert explain["learn"]["needed"] == 4
        assert explain["learn"]["target"] == 9
        assert explain["learn"]["days"] == 3.0
        assert explain["practice"]["notes"] == 2
        assert explain["practice"]["waiting"] == 2
        assert explain["practice"]["days"] == 7.0
        assert explain["mock"] is None

    def test_the_focus_names_the_stage_decks(self):
        report = _report([*_lessons(5, 10), _locked(1)])

        assert report.steps("llm::rag")["decks"] == [
            {"deck": "Prep::Serving::1 Learn", "role": "learn", "cards": 10},
            {"deck": "Prep::Serving::2 Practice", "role": "practice", "cards": 1},
        ]


class TestNextUnlock:
    def test_picks_the_smallest_deficit_that_opens_a_note(self):
        cards = [
            *_lessons(7, 10, topic=RAG),
            *_lessons(2, 10, topic=EVAL, note0=800),
            _locked(1, topics=frozenset({RAG})),
            _locked(2, topics=frozenset({RAG})),
            _locked(3, topics=frozenset({EVAL})),
        ]

        upcoming = _report(cards).payload()["next"]

        assert upcoming["key"] == "llm::rag"
        assert (upcoming["needed"], upcoming["opens"]) == (2, 2)
        assert (upcoming["secure"], upcoming["target"], upcoming["total"]) == (7, 9, 10)
        assert upcoming["query"] == '"tag:topic::llm::rag" (mid:10) -is:suspended'

    def test_a_note_missing_two_topics_opens_nothing_alone(self):
        both = _locked(1, topics=frozenset({RAG, EVAL}))
        cards = [*_lessons(2, 10), *_lessons(2, 10, topic=EVAL, note0=800), both]

        assert _report(cards).payload()["next"] is None


class TestDrawer:
    def test_steps_run_in_teaching_order_with_the_current_one_marked(self):
        cards = [*_lessons(2, 3), _locked(1, position=5)]

        drawer = _report(cards).steps("llm::rag")

        assert drawer is not None
        assert [s["state"] for s in drawer["steps"]] == [
            "secure",
            "secure",
            "new",
            "locked",
        ]
        assert [s["current"] for s in drawer["steps"]] == [False, False, True, False]
        assert drawer["steps"][0]["note"] == "Lesson 0"

    def test_why_a_note_is_locked(self):
        drawer = _report([*_lessons(5, 10), _locked(1)]).steps("llm::rag")

        assert drawer["locked"][0]["missing"] == [{"label": "rag", "needed": 4}]
        assert "has-cd:omsp" in drawer["query"]

    def test_an_unknown_topic_has_no_drawer(self):
        report = _report(_lessons(1, 2))

        assert report.steps("nope") is None
        assert report.knows("llm::rag") and not report.knows("nope")


class TestEmpty:
    @pytest.mark.parametrize("state", ["off", "empty"])
    def test_an_empty_map_says_why(self, state):
        assert PathReport.empty(state).payload() == {"state": state, "fsrs": True}


class TestPlain:
    def test_markup_and_entities_and_length(self):
        assert plain("<div>Tell&nbsp;me <b>about</b></div>") == "Tell me about"
        assert plain("x" * 100).endswith("…") and len(plain("x" * 100)) == 80


class TestNoteStates:
    """Where each gated note stands, for Conversation View's steps."""

    def test_a_locked_note_says_why_and_its_topics_lessons_deck(self):
        report = _report([*_lessons(5, 10), _locked(1)])

        (state,) = report.note_states([1, 900, 77]).values()

        assert state["state"] == "locked" and state["locked"] is True
        assert state["missing"] == [{"label": "rag", "needed": 4}]
        assert state["topics"] == [
            {"key": "llm::rag", "label": "rag", "learnDeck": "Prep::Serving::1 Learn"}
        ]

    def test_an_open_note_is_new_studying_or_secure(self):
        fresh = card(Role.PRACTICE, note=2, topics=frozenset({RAG}), home_deck_id=4)
        studied = card(
            Role.PRACTICE, note=3, topics=frozenset({RAG}), home_deck_id=4, reps=2
        )

        states = _report([*_lessons(10, 10), fresh, studied]).note_states([2, 3])

        assert (states[2]["state"], states[3]["state"]) == ("new", "studying")
        assert states[2]["missing"] == [] and states[2]["locked"] is False

    def test_lessons_are_not_listed(self):
        assert _report(_lessons(1, 2)).note_states([900, 901]) == {}


def _two_stage(cards, plan=None) -> PathReport:
    """The map of a path whose Mock cards wait on the lessons (ADR-128)."""
    decks = {**DECKS, 6: "Prep::Serving::3 Mock"}
    snapshot = PathSnapshot(cards=tuple(cards), decks=decks, today=200)
    tree = TopicTree()
    for c in snapshot.cards:
        tree.add(c.topics, c.role.value, secure=c.secure, started=c.reps > 0)
    gate = PathGate(tree, RULES, mock_waits_on=Role.LEARN)
    budgets = {Role.MOCK: DailyBudget(2)}
    return ReportBuilder(DeckLayout("", {**STAGES, Role.PRACTICE: ""})).build(
        snapshot, tree, gate, plan or PathPlan(), budgets
    )


def _exam(note: int, deck: int = 6) -> PathCard:
    return card(
        Role.MOCK,
        note=note,
        queue=-1,
        custom={MARK_KEY: LOCKED},
        home_deck_id=deck,
        note_type_id=30,
    )


class TestATwoStageMap:
    """Learn → mock: no practice stage, and a Mock waits on the lessons."""

    def test_it_says_how_many_stages_it_has(self):
        assert _two_stage([*_lessons(5, 10), _exam(1)]).payload()["stages"] == 2
        assert _report([*_lessons(5, 10), _locked(1)]).payload()["stages"] == 3

    def test_its_lanes_run_learn_then_mock(self):
        payload = _two_stage([*_lessons(5, 10), _exam(1)]).payload()

        (serving,) = payload["tracks"]
        assert [s["role"] for s in serving["stages"]] == ["learn", "mock"]

    def test_a_topic_not_learned_opens_its_mock_next(self):
        payload = _two_stage([*_lessons(5, 10), _exam(1)]).payload()

        rag = next(n for n in payload["topics"] if n["key"] == "llm::rag")
        assert rag["next"] == {
            "role": "mock",
            "needed": 4,
            "waiting": 1,
            "waitsOn": "learn",
        }
        assert rag["status"] == "learning"

    def test_once_learned_it_is_mock_ready_and_waits_for_nothing(self):
        payload = _two_stage([*_lessons(9, 10), _exam(1)]).payload()

        rag = next(n for n in payload["topics"] if n["key"] == "llm::rag")
        assert (rag["status"], rag["next"]) == ("mock_ready", None)

    def test_the_next_unlock_points_at_the_lessons(self):
        upcoming = _two_stage([*_lessons(7, 10), _exam(1)]).payload()["next"]

        assert (upcoming["role"], upcoming["needed"]) == ("mock", 2)
        assert upcoming["query"] == '"tag:topic::llm::rag" (mid:10) -is:suspended'

    def test_the_flow_draws_lessons_straight_to_the_mock(self):
        drawer = _two_stage([*_lessons(9, 10), _exam(1)]).steps("llm::rag")

        kinds = [n["kind"] for n in drawer["flow"]["nodes"]]
        assert kinds == ["learn", "mock"]
        assert [e["state"] for e in drawer["flow"]["edges"]] == ["met"]
