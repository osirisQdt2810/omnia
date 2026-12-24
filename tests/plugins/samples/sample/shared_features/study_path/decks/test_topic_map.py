"""Which group each topic names: by the group's name, else by the cards already in it."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.shared_features.study_path.decks import DeckLayout
from omnia.plugins.samples.sample.shared_features.study_path.decks.topic_map import (
    TopicDeckMap,
    TopicMatch,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import Role
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath

STAGES = {Role.LEARN: "1 Learn", Role.PRACTICE: "2 Practice", Role.MOCK: "3 Mock"}


def _map(
    groups: list[str], cards: list[tuple[TopicPath, str]], tracks_deck: str = ""
) -> TopicDeckMap:
    return TopicDeckMap(DeckLayout(tracks_deck, STAGES), set(groups), cards)


def _tagged(*topics: TopicPath, home: str = "Default") -> list[tuple[TopicPath, str]]:
    return [(topic, home) for topic in topics]


class TestByName:
    def test_the_same_name(self):
        topic = TopicPath.of("ai-ml-system-design", "x")
        found = _map(
            ["Prep::01 AI-ML System Design", "Prep::02 Behavioral"], _tagged(topic)
        )

        assert found.find(topic) == TopicMatch("Prep::01 AI-ML System Design", 1)

    def test_a_short_tag_and_a_full_name(self):
        topic = TopicPath.of("web-dev", "http-apis", "rest")
        groups = [
            "Interview::01 Web Development",
            "Interview::01 Web Development::02 HTTP and APIs",
            "Interview::01 Web Development::03 Caching",
        ]

        found = _map(groups, _tagged(topic)).find(topic)

        assert found == TopicMatch("Interview::01 Web Development::02 HTTP and APIs", 2)

    def test_one_group_per_topic_the_best_first(self):
        classic = TopicPath.of("classic-ds")
        plain = TopicPath.of("ds")
        groups = ["P::01 Data Structures (Classic)", "P::02 Advanced Data Structures"]

        found = _map(groups, _tagged(classic, plain))

        assert found.find(classic).group == "P::01 Data Structures (Classic)"
        assert found.find(plain).group == "P::02 Advanced Data Structures"

    def test_two_groups_of_one_name_are_ambiguous(self):
        topic = TopicPath.of("behavioral")

        found = _map(["A::Behavioral", "B::02 Behavioral"], _tagged(topic))

        assert found.find(topic) == TopicMatch(ambiguous=True)

    @pytest.mark.parametrize("tracks_deck", ["", "Interview"])
    def test_the_deepest_group_wins(self, tracks_deck):
        groups = [
            "Interview::01 Serving",
            "Interview::01 Serving::02 RAG",
            "Interview::01 Serving::03 Batching",
        ]
        technique = TopicPath.of("serving", "rag", "chunking")
        track = TopicPath.of("serving")

        found = _map(groups, _tagged(technique, track), tracks_deck)

        assert found.find(technique) == TopicMatch("Interview::01 Serving::02 RAG", 2)
        assert found.find(track) == TopicMatch("Interview::01 Serving", 1)

    def test_a_tracks_deck_matches_from_the_track_down(self):
        topic = TopicPath.of("rag")

        found = _map(["Interview::01 Serving::02 RAG"], _tagged(topic), "Interview")

        assert found.find(topic) == TopicMatch()


class TestByCards:
    def test_a_renamed_group_keeps_its_topic(self):
        topic = TopicPath.of("networking")
        cards = _tagged(topic, topic, home="Prep::Old notes::1 Learn")

        found = _map(["Prep::Old notes"], [*cards, (topic, "Default")])

        assert found.find(topic).group == "Prep::Old notes"

    def test_half_the_cards_is_not_enough(self):
        topic = TopicPath.of("networking")
        cards = [(topic, "Prep::Old notes"), (topic, "Default")]

        assert _map(["Prep::Old notes"], cards).find(topic) == TopicMatch()

    def test_a_deck_around_every_track_is_not_picked(self):
        web, data = TopicPath.of("web"), TopicPath.of("data")
        cards = [
            *_tagged(web, web, home="A::Wrap::One::1 Learn"),
            *_tagged(data, data, home="A::Wrap::Two::1 Learn"),
        ]

        found = _map(["A::Wrap", "A::Wrap::One", "A::Wrap::Two"], cards)

        assert found.find(web).group == "A::Wrap::One"
        assert found.find(data).group == "A::Wrap::Two"

    def test_the_name_breaks_a_tie(self):
        track, rag = TopicPath.of("llm"), TopicPath.of("llm", "rag")
        cards = [(rag, "P::Serving::Batching::1 Learn"), (track, "P::Serving")]
        groups = ["P::Serving", "P::Serving::RAG", "P::Serving::Batching"]

        found = _map(groups, cards)

        assert found.find(rag) == TopicMatch("P::Serving::RAG", 2)
