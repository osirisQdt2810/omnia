"""The topic tree: one count per card per node, groups rolling their children up."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.study_path.topics import (
    TopicPath,
    TopicTree,
)

A = TopicPath.of("a")
AB = TopicPath.of("a", "b")
AC = TopicPath.of("a", "c")


class TestCounting:
    def test_a_card_on_two_topics_of_one_group_counts_once_there(self):
        tree = TopicTree()

        tree.add({AB, AC}, "learn", secure=True, started=True)

        assert tree.tally(A).learn_total == 1
        assert tree.tally(A).learn_secure == 1
        assert tree.tally(AB).learn_total == tree.tally(AC).learn_total == 1

    def test_roles_count_apart(self):
        tree = TopicTree()

        tree.add({AB}, "learn", secure=True)
        tree.add({AB}, "practice", started=True)
        tree.add({AB}, "mock")

        tally = tree.tally(AB)
        assert (tally.learn_total, tally.learn_secure) == (1, 1)
        assert (tally.practice_total, tally.practice_started) == (1, 1)
        assert tally.mock_total == 1

    def test_an_unknown_topic_is_all_zero(self):
        assert TopicTree().tally(A).learn_total == 0
        assert not TopicTree().has(A)


class TestShape:
    def test_nodes_roots_and_children(self):
        tree = TopicTree()
        tree.add({AB}, "learn")
        tree.add({AC}, "learn")

        assert [n.key for n in tree.nodes()] == ["a", "a::b", "a::c"]
        assert tree.roots() == [A]
        assert tree.children(A) == [AB, AC]
        assert tree.children(AB) == []
