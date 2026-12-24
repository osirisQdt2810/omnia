"""The sub-deck each topic's lessons sit in, read from the learn cards."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.study_path.decks import DeckLayout
from omnia.plugins.samples.sample.shared_features.study_path.decks.subdecks import (
    TopicSubdecks,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import Role
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath

LAYOUT = DeckLayout("Interview", {Role.LEARN: "1 Learn", Role.PRACTICE: "2 Interview"})
GROUP = "Interview::01 Systems"
A = TopicPath.of("systems", "a")
B = TopicPath.of("systems", "b")


def _subdecks(*lessons: tuple[frozenset[TopicPath], str]) -> TopicSubdecks:
    return TopicSubdecks(LAYOUT, lessons)


class TestTopicSubdecks:
    def test_the_subdeck_holding_most_of_the_topics_lessons(self):
        found = _subdecks(
            (frozenset({A}), f"{GROUP}::1 Learn::01 Alpha"),
            (frozenset({A}), f"{GROUP}::1 Learn::01 Alpha::Deeper"),
            (frozenset({A}), f"{GROUP}::1 Learn::02 Other"),
        )

        assert found.of(A, GROUP) == "01 Alpha"

    def test_a_tie_goes_to_the_name_sorting_first(self):
        found = _subdecks(
            (frozenset({A}), f"{GROUP}::1 Learn::02 Beta"),
            (frozenset({A}), f"{GROUP}::1 Learn::01 Alpha"),
        )

        assert found.of(A, GROUP) == "01 Alpha"

    def test_lessons_in_the_stage_deck_itself_name_no_subdeck(self):
        assert _subdecks((frozenset({A}), f"{GROUP}::1 Learn")).of(A, GROUP) is None

    def test_a_lesson_on_several_topics_or_outside_a_learn_deck_is_not_read(self):
        found = _subdecks(
            (frozenset({A, B}), f"{GROUP}::1 Learn::01 Alpha"),
            (frozenset({A}), f"{GROUP}::2 Interview::01 Alpha"),
            (frozenset({A}), "Default"),
        )

        assert found.of(A, GROUP) is None

    def test_another_group_has_its_own_answer(self):
        found = _subdecks((frozenset({A}), f"{GROUP}::1 Learn::01 Alpha"))

        assert found.of(A, "Interview::02 Other") is None
