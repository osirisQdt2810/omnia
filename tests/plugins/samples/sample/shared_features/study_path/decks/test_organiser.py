"""Organise decks, the dry run: where each card goes, what is skipped, what is flagged."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.shared_features.study_path.decks import (
    DeckLayout,
    DeckOrganiser,
    MovePlan,
)
from omnia.plugins.samples.sample.shared_features.study_path.decks.organiser import (
    AMBIGUOUS,
    FILTERED,
    NO_TRACK,
    CardPlacement,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    PathSnapshot,
    Role,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import card

STAGES = {Role.LEARN: "1 Learn", Role.PRACTICE: "2 Practice", Role.MOCK: "3 Mock"}
DECKS = {
    1: "Default",
    2: "Prep::Serving",
    3: "Prep::Serving::1 Learn",
    4: "Prep::Serving::2 Practice",
    5: "Prep::Serving::2 Practice::Deep",
    6: "Filtered",
    7: "Prep::Behavioral",
    8: "Elsewhere::Behavioral",
}
SERVING = TopicPath.of("serving", "rag")


def _plan(*cards, presets=None, tracks_deck: str = "Prep") -> MovePlan:
    snapshot = PathSnapshot(
        cards=cards,
        decks=DECKS,
        filtered_decks=frozenset({6}),
        presets=presets or {},
    )
    return DeckOrganiser(DeckLayout(tracks_deck, STAGES)).plan(snapshot)


class TestWhereEachCardGoes:
    def test_a_card_in_its_track_goes_to_its_stage_deck(self):
        practice = card(Role.PRACTICE, home_deck_id=2)

        plan = _plan(practice)

        assert plan.moves == (
            CardPlacement(
                practice.card_id, "Prep::Serving", "Prep::Serving::2 Practice"
            ),
        )
        assert plan.create == ()

    def test_a_card_already_in_its_stage_or_below_stays(self):
        assert _plan(card(Role.PRACTICE, home_deck_id=4)).moves == ()
        assert _plan(card(Role.PRACTICE, home_deck_id=5)).moves == ()

    def test_a_missing_stage_deck_is_created(self):
        plan = _plan(card(Role.MOCK, home_deck_id=2))

        assert plan.create == ("Prep::Serving::3 Mock",)

    def test_a_card_outside_every_track_goes_by_its_topic(self):
        stray = card(Role.LEARN, home_deck_id=1, topics=frozenset({SERVING}))

        (move,) = _plan(stray).moves

        assert move.to_deck == "Prep::Serving::1 Learn"

    def test_a_learn_card_in_a_track_without_learning_creates_nothing_else(self):
        plan = _plan(card(Role.PRACTICE, home_deck_id=7))

        assert plan.create == ("Prep::Behavioral::2 Practice",)


class TestSkipped:
    def test_a_filtered_card_waits(self):
        plan = _plan(card(Role.PRACTICE, home_deck_id=2, filtered=True))

        assert plan.moves == () and plan.skipped == {FILTERED: 1}

    def test_no_track_and_no_topic_match(self):
        lost = card(
            Role.PRACTICE, home_deck_id=1, topics=frozenset({TopicPath.of("x")})
        )

        assert _plan(lost).skipped == {NO_TRACK: 1}

    def test_a_topic_naming_two_tracks_is_ambiguous(self):
        topic = frozenset({TopicPath.of("behavioral")})
        lost = card(Role.PRACTICE, home_deck_id=1, topics=topic)

        plan = _plan(lost, tracks_deck="")
        assert plan.skipped == {NO_TRACK: 1}  # neither is a track without stage decks

        decks_with_stages = {
            **DECKS,
            9: "Prep::Behavioral::1 Learn",
            10: "Elsewhere::Behavioral::1 Learn",
        }
        snapshot = PathSnapshot(cards=(lost,), decks=decks_with_stages)
        plan = DeckOrganiser(DeckLayout("", STAGES)).plan(snapshot)
        assert plan.skipped == {AMBIGUOUS: 1}

    def test_a_card_with_no_role_is_left_out(self):
        assert _plan(card(Role.NONE, home_deck_id=2)).moves == ()


class TestPresets:
    def test_a_different_preset_is_flagged(self):
        plan = _plan(
            card(Role.PRACTICE, home_deck_id=2), presets={2: "Fast", 4: "Slow"}
        )

        assert plan.moves[0].preset_changes

    def test_the_same_preset_is_not(self):
        plan = _plan(card(Role.PRACTICE, home_deck_id=2), presets={2: "A", 4: "A"})

        assert not plan.moves[0].preset_changes


class TestTheFingerprint:
    def test_stable_and_order_independent(self):
        a = card(Role.PRACTICE, home_deck_id=2)
        b = card(Role.LEARN, home_deck_id=2)

        assert _plan(a, b).fingerprint == _plan(b, a).fingerprint
        assert len(_plan(a).fingerprint) == 40
        assert _plan(a).fingerprint != _plan(a, b).fingerprint

    def test_payload_groups_from_and_to(self):
        a = card(Role.PRACTICE, home_deck_id=2)
        b = card(Role.PRACTICE, home_deck_id=2)

        payload = _plan(a, b).payload()

        assert payload["count"] == 2
        assert payload["groups"] == [
            {
                "from": "Prep::Serving",
                "to": "Prep::Serving::2 Practice",
                "count": 2,
                "presetChanges": False,
            }
        ]
        assert _plan(a, b).by_target() == {
            "Prep::Serving::2 Practice": [a.card_id, b.card_id]
        }


class TestDeepDecks:
    """Interview::NN Track::NN Section::{1 Learn, 2 Interview, 3 Mock}, + 9 Track Mock."""

    DEEP = {
        1: "Default",
        2: "Interview::01 Serving",
        3: "Interview::01 Serving::02 RAG",
        4: "Interview::01 Serving::02 RAG::1 Learn",
        5: "Interview::01 Serving::03 Batching::2 Interview",
    }
    DEEP_STAGES = {
        Role.LEARN: "1 Learn",
        Role.PRACTICE: "2 Interview",
        Role.MOCK: "3 Mock",
    }

    def _plan(self, *cards, tracks_deck: str = "Interview") -> MovePlan:
        layout = DeckLayout(tracks_deck, self.DEEP_STAGES, "9 Track Mock")
        snapshot = PathSnapshot(cards=cards, decks=self.DEEP)
        return DeckOrganiser(layout).plan(snapshot)

    def test_each_role_goes_to_its_section_stage_deck_by_its_technique_tag(self):
        technique = frozenset({TopicPath.of("serving", "rag", "chunking")})
        learn = card(Role.LEARN, home_deck_id=1, topics=technique)
        practice = card(Role.PRACTICE, home_deck_id=1, topics=technique)

        plan = self._plan(learn, practice)

        assert {m.card_id: m.to_deck for m in plan.moves} == {
            learn.card_id: "Interview::01 Serving::02 RAG::1 Learn",
            practice.card_id: "Interview::01 Serving::02 RAG::2 Interview",
        }
        assert plan.create == ("Interview::01 Serving::02 RAG::2 Interview",)

    @pytest.mark.parametrize("tracks_deck", ["Interview", ""])
    def test_a_section_mock_and_a_track_mock(self, tracks_deck):
        section = card(
            Role.MOCK,
            home_deck_id=1,
            topics=frozenset({TopicPath.of("serving", "batching")}),
        )
        track = card(
            Role.MOCK, home_deck_id=1, topics=frozenset({TopicPath.of("serving")})
        )

        plan = self._plan(section, track, tracks_deck=tracks_deck)

        assert {m.card_id: m.to_deck for m in plan.moves} == {
            section.card_id: "Interview::01 Serving::03 Batching::3 Mock",
            track.card_id: "Interview::01 Serving::9 Track Mock",
        }

    def test_a_card_already_in_its_section_stage_stays(self):
        technique = frozenset({TopicPath.of("serving", "rag", "chunking")})

        assert (
            self._plan(card(Role.LEARN, home_deck_id=4, topics=technique)).moves == ()
        )

    def test_with_no_tag_the_card_stays_in_its_own_section(self):
        plan = self._plan(card(Role.MOCK, home_deck_id=5, topics=frozenset()))

        assert plan.moves[0].to_deck == "Interview::01 Serving::03 Batching::3 Mock"

    @pytest.mark.parametrize("tracks_deck", ["Interview", ""])
    def test_a_short_tag_finds_a_deck_named_in_full(self, tracks_deck):
        names = [
            "Default",
            "Interview",
            "Interview::01 Web Development",
            "Interview::01 Web Development::02 HTTP and APIs",
            "Interview::01 Web Development::02 HTTP and APIs::1 Learn",
            "Interview::02 Data Structures (Classic)",
            "Interview::02 Data Structures (Classic)::01 Trees",
            "Interview::02 Data Structures (Classic)::01 Trees::1 Learn",
        ]
        decks = dict(enumerate(names, start=1))
        web = card(
            Role.PRACTICE,
            home_deck_id=1,
            topics=frozenset({TopicPath.of("web-dev", "http-apis", "rest")}),
        )
        trees = card(
            Role.LEARN,
            home_deck_id=1,
            topics=frozenset({TopicPath.of("classic-ds", "trees")}),
        )
        layout = DeckLayout(tracks_deck, self.DEEP_STAGES, "9 Track Mock")

        plan = DeckOrganiser(layout).plan(PathSnapshot(cards=(web, trees), decks=decks))

        assert {m.card_id: m.to_deck for m in plan.moves} == {
            web.card_id: "Interview::01 Web Development::02 HTTP and APIs::2 Interview",
            trees.card_id: "Interview::02 Data Structures (Classic)::01 Trees::1 Learn",
        }

    def test_a_renamed_deck_keeps_the_cards_of_its_topic(self):
        decks = {1: "Default", 2: "Interview::Old notes::1 Learn"}
        topic = frozenset({TopicPath.of("networking")})
        placed = [card(Role.LEARN, home_deck_id=2, topics=topic) for _ in range(3)]
        newcomer = card(Role.PRACTICE, home_deck_id=1, topics=topic)
        layout = DeckLayout("Interview", self.DEEP_STAGES)

        plan = DeckOrganiser(layout).plan(
            PathSnapshot(cards=(*placed, newcomer), decks=decks)
        )

        assert [(m.card_id, m.to_deck) for m in plan.moves] == [
            (newcomer.card_id, "Interview::Old notes::2 Interview")
        ]


class TestPerTopicPractice:
    """``…::2 Interview::NN <topic>`` beside ``…::1 Learn::NN <topic>``; Cross-topic; mocks."""

    DECKS = {
        1: "Default",
        2: "Interview::01 Systems",
        3: "Interview::01 Systems::01 Storage",
        4: "Interview::01 Systems::01 Storage::1 Learn",
        5: "Interview::01 Systems::01 Storage::1 Learn::03 Replication",
        6: "Interview::01 Systems::01 Storage::1 Learn::04 Sharding",
        7: "Interview::01 Systems::01 Storage::2 Interview",
        8: "Interview::01 Systems::02 Caching",
        9: "Interview::01 Systems::02 Caching::1 Learn::01 Eviction",
        10: "Interview::01 Systems::02 Caching::2 Interview",
        11: "Interview::01 Systems::01 Storage::3 Mock",
        12: "Interview::01 Systems::9 Track Mock",
        13: "Interview::01 Systems::01 Storage::2 Interview::99 Cross-topic",
    }
    STAGES = {Role.LEARN: "1 Learn", Role.PRACTICE: "2 Interview", Role.MOCK: "3 Mock"}
    REPLICATION = TopicPath.of("systems", "storage", "replication")
    SHARDING = TopicPath.of("systems", "storage", "sharding")
    EVICTION = TopicPath.of("systems", "caching", "eviction")

    def _lessons(self) -> list:
        return [
            card(Role.LEARN, home_deck_id=5, topics=frozenset({self.REPLICATION})),
            card(Role.LEARN, home_deck_id=6, topics=frozenset({self.SHARDING})),
            card(Role.LEARN, home_deck_id=9, topics=frozenset({self.EVICTION})),
        ]

    def _targets(self, *cards) -> dict[int, str]:
        layout = DeckLayout("Interview", self.STAGES, "9 Track Mock")
        snapshot = PathSnapshot(cards=(*self._lessons(), *cards), decks=self.DECKS)
        return {
            m.card_id: m.to_deck for m in DeckOrganiser(layout).plan(snapshot).moves
        }

    def test_practice_on_one_topic_goes_beside_its_lessons(self):
        practice = card(
            Role.PRACTICE, home_deck_id=7, topics=frozenset({self.REPLICATION})
        )

        assert self._targets(practice) == {
            practice.card_id: (
                "Interview::01 Systems::01 Storage::2 Interview::03 Replication"
            )
        }

    def test_a_topic_whose_lessons_keep_no_subdeck_stays_in_the_stage_deck(self):
        topic = frozenset({TopicPath.of("systems", "storage", "indexes")})

        assert self._targets(card(Role.PRACTICE, home_deck_id=7, topics=topic)) == {}

    def test_practice_on_several_topics_goes_to_cross_topic(self):
        both = frozenset({self.REPLICATION, self.SHARDING})
        practice = card(Role.PRACTICE, home_deck_id=7, topics=both)

        assert self._targets(practice) == {
            practice.card_id: (
                "Interview::01 Systems::01 Storage::2 Interview::99 Cross-topic"
            )
        }

    def test_several_topics_stay_in_the_section_holding_one_of_them(self):
        # "caching" sorts before "storage": by its first topic it would move to Caching.
        spread = frozenset({self.REPLICATION, self.EVICTION})
        kept = card(Role.PRACTICE, home_deck_id=13, topics=spread)
        loose = card(Role.PRACTICE, home_deck_id=1, topics=spread)

        assert self._targets(kept, loose) == {
            loose.card_id: (
                "Interview::01 Systems::02 Caching::2 Interview::99 Cross-topic"
            )
        }

    def test_a_track_mock_on_techniques_of_several_sections_stays(self):
        mock = card(
            Role.MOCK,
            home_deck_id=12,
            topics=frozenset({self.REPLICATION, self.EVICTION}),
        )

        assert self._targets(mock) == {}

    def test_a_mock_pushback_stays_beside_its_mock(self):
        pushback = card(
            Role.PRACTICE,
            home_deck_id=11,
            topics=frozenset({self.REPLICATION, self.SHARDING}),
        )

        assert self._targets(pushback) == {}

    def test_a_practice_card_in_a_learn_deck_still_moves(self):
        stray = card(
            Role.PRACTICE, home_deck_id=5, topics=frozenset({self.REPLICATION})
        )

        assert self._targets(stray) == {
            stray.card_id: (
                "Interview::01 Systems::01 Storage::2 Interview::03 Replication"
            )
        }
