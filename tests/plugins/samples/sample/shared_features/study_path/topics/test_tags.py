"""Topic tags: paths below the prefix, groups, labels, and the per-string cache."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.study_path.topics import (
    TopicParser,
    TopicPath,
)


class TestTopicPath:
    def test_key_and_label(self):
        topic = TopicPath.of("LLM-Serving", "RAG_basics")

        assert topic.key == "llm-serving::rag_basics"
        assert topic.label == "RAG basics"

    def test_ancestors_run_outward_from_itself(self):
        topic = TopicPath.of("a", "b", "c")

        assert [t.key for t in topic.ancestors()] == ["a::b::c", "a::b", "a"]

    def test_case_does_not_change_identity(self):
        assert TopicPath.of("RAG") == TopicPath.of("rag")
        assert hash(TopicPath.of("RAG")) == hash(TopicPath.of("rag"))

    def test_a_group_contains_what_sits_under_it(self):
        group = TopicPath.of("a")

        assert group.contains(TopicPath.of("a", "b"))
        assert group.contains(group)
        assert not TopicPath.of("a", "b").contains(group)
        assert not group.contains(TopicPath.of("ab"))

    def test_leaves_drop_a_group_of_another_topic(self):
        a, ab, c = TopicPath.of("a"), TopicPath.of("a", "b"), TopicPath.of("c")

        assert TopicPath.leaves([a, ab, c]) == {ab, c}

    def test_from_key_round_trips(self):
        assert TopicPath.from_key("a::b") == TopicPath.of("a", "b")


class TestTopicParser:
    def test_reads_every_topic_and_ignores_other_tags(self):
        topics = TopicParser().parse(" topic::rag::basics verify topic::eval leech ")

        assert {t.key for t in topics} == {"rag::basics", "eval"}

    def test_the_prefix_ignores_case(self):
        assert {t.key for t in TopicParser().parse("Topic::RAG")} == {"rag"}

    def test_a_bare_prefix_tag_is_no_topic(self):
        assert TopicParser().parse("topic topic::") == frozenset()

    def test_a_custom_prefix(self):
        parser = TopicParser("skill::")

        assert parser.prefix == "skill"
        assert {t.key for t in parser.parse("skill::sql topic::rag")} == {"sql"}

    def test_each_string_is_parsed_once(self):
        parser = TopicParser()

        first = parser.parse("topic::a")

        assert parser.parse("topic::a") is first

    def test_the_label_keeps_the_written_case(self):
        (topic,) = TopicParser().parse("topic::LLM-Serving::RAG-basics")

        assert topic.label == "RAG basics"
