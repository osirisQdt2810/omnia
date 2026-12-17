"""Groups and stage decks read from deck names, at any depth."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample_library.study_path.decks import DeckLayout, DeckPlace
from omnia.plugins.samples.sample_library.study_path.decks.layout import slug
from omnia.plugins.samples.sample_library.study_path.rules import Role
from omnia.plugins.samples.sample_library.study_path.topics import TopicPath

STAGES = {Role.LEARN: "1 Learn", Role.PRACTICE: "2 Interview", Role.MOCK: "3 Mock"}
TRACK_MOCK = "9 Track Mock"


class TestSlug:
    def test_drops_the_number_and_joins_words(self):
        assert slug("01 AI-ML System Design") == "ai-ml-system-design"
        assert slug("2. Interview") == "interview"


class TestPlace:
    def test_a_stage_deck_names_its_group_and_role(self):
        layout = DeckLayout("", STAGES)

        assert layout.place("Prep::01 Serving::2 interview") == DeckPlace(
            "Prep::01 Serving", Role.PRACTICE, "2 interview"
        )

    def test_the_stage_number_and_case_do_not_matter(self):
        assert DeckLayout("", STAGES).place("Prep::T::learn").role is Role.LEARN

    def test_a_deck_with_no_stage_is_nowhere_without_a_tracks_deck(self):
        assert DeckLayout("", STAGES).place("Prep::T") == DeckPlace()

    def test_with_a_tracks_deck_every_deck_under_it_is_a_group(self):
        layout = DeckLayout("Prep", STAGES)

        assert layout.place("Prep::T") == DeckPlace("Prep::T")
        assert layout.place("Prep::T::S") == DeckPlace("Prep::T::S")
        assert layout.place("Prep::T::3 Mock::extra").group == "Prep::T"
        assert layout.place("Other::T::1 Learn") == DeckPlace()
        assert layout.place("Prep") == DeckPlace()

    @pytest.mark.parametrize(
        ("deck", "group", "role"),
        [
            (
                "Interview::01 Serving::02 RAG::1 Learn",
                "Interview::01 Serving::02 RAG",
                Role.LEARN,
            ),
            (
                "Interview::01 Serving::02 RAG::2 Interview",
                "Interview::01 Serving::02 RAG",
                Role.PRACTICE,
            ),
            (
                "Interview::01 Serving::02 RAG::3 Mock",
                "Interview::01 Serving::02 RAG",
                Role.MOCK,
            ),
            ("Interview::01 Serving::9 Track Mock", "Interview::01 Serving", Role.MOCK),
            ("A::B::C::D::E::1 Learn", "A::B::C::D::E", Role.LEARN),
        ],
    )
    def test_any_depth_and_the_track_mock(self, deck, group, role):
        layout = DeckLayout("Interview", STAGES, TRACK_MOCK)
        place = DeckLayout("", STAGES, TRACK_MOCK).place(deck)

        assert (place.group, place.role) == (group, role)
        if deck.startswith("Interview"):
            assert layout.place(deck).group == group

    def test_target_and_name(self):
        layout = DeckLayout("Prep", STAGES, TRACK_MOCK)

        assert layout.target("Prep::T::S", Role.MOCK) == "Prep::T::S::3 Mock"
        assert (
            layout.target("Prep::T", Role.MOCK, track=True) == "Prep::T::9 Track Mock"
        )
        assert layout.target("Prep::T", Role.LEARN, track=True) == "Prep::T::1 Learn"
        assert DeckLayout("Prep", STAGES).target("Prep::T", Role.MOCK, track=True) == (
            "Prep::T::3 Mock"
        )
        assert layout.name("Prep::T::02 RAG") == "02 RAG"


class TestTracks:
    def test_with_a_tracks_deck_its_children_are_the_tracks(self):
        layout = DeckLayout("Interview", STAGES)

        assert layout.is_track("Interview::01 Serving")
        assert not layout.is_track("Interview::01 Serving::02 RAG")

    def test_without_one_a_group_holding_groups_is_a_track(self):
        layout = DeckLayout("", STAGES)
        groups = {"P::Serving", "P::Serving::RAG", "P::Flat"}

        assert layout.is_track("P::Serving", groups)
        assert not layout.is_track("P::Serving::RAG", groups)
        assert not layout.is_track("P::Flat", groups)


class TestGroupsForTopic:
    def test_matches_by_slug(self):
        layout = DeckLayout("", STAGES)
        groups = ["Prep::01 AI-ML System Design", "Prep::02 Behavioral"]

        found = layout.groups_for_topic(
            TopicPath.of("ai-ml-system-design", "x"), groups
        )

        assert found == ["Prep::01 AI-ML System Design"]

    def test_two_groups_of_one_name_are_both_found(self):
        layout = DeckLayout("", STAGES)

        found = layout.groups_for_topic(
            TopicPath.of("behavioral"), ["A::Behavioral", "B::02 Behavioral"]
        )

        assert len(found) == 2

    @pytest.mark.parametrize("tracks_deck", ["", "Interview"])
    def test_the_deepest_group_wins(self, tracks_deck):
        layout = DeckLayout(tracks_deck, STAGES)
        groups = [
            "Interview::01 Serving",
            "Interview::01 Serving::02 RAG",
            "Interview::01 Serving::03 Batching",
        ]
        technique = TopicPath.of("serving", "rag", "chunking")

        assert layout.groups_for_topic(technique, groups) == [
            "Interview::01 Serving::02 RAG"
        ]
        assert layout.matched("Interview::01 Serving::02 RAG", technique) == 2
        assert layout.groups_for_topic(TopicPath.of("serving"), groups) == [
            "Interview::01 Serving"
        ]

    def test_a_tracks_deck_matches_from_the_track_down(self):
        layout = DeckLayout("Interview", STAGES)

        assert (
            layout.groups_for_topic(
                TopicPath.of("rag"), ["Interview::01 Serving::02 RAG"]
            )
            == []
        )
