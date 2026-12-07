"""The features and samples a question names, and where their guides and code are."""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge import Topic, TopicResolver, Topics
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer


def _resolver() -> TopicResolver:
    return TopicResolver(
        Tokenizer(),
        [
            Topic(("Memory Stages", "word_mastery"), "memory-stages", "plugins/r/wm"),
            Topic(
                ("Typing Accuracy", "typed_accuracy"), "typed-accuracy", "plugins/g/ta"
            ),
            Topic(("Overdue Guard", "overdue_guard"), "overdue-guard", "plugins/g/og"),
            Topic(("Interview Speaking",), "interview-speaking"),
            Topic(("Cultivation",), "cultivation", "plugins/p/cultivation"),
        ],
    )


class TestNamed:
    def test_every_name_counts_in_the_order_it_is_named(self):
        topics = _resolver().named(
            "When I use Interview Speaking, what happens if I enable Typing Accuracy "
            "and Overdue Guard but not Memory Stages?"
        )

        assert topics == Topics(
            guides=(
                "interview-speaking",
                "typed-accuracy",
                "overdue-guard",
                "memory-stages",
            ),
            code=("plugins/g/ta", "plugins/g/og", "plugins/r/wm"),
        )

    def test_names_inside_a_vietnamese_sentence_count(self):
        topics = _resolver().named(
            "Khi dùng Interview Speaking, bật Typing Accuracy và Overdue Guard nhưng "
            "không bật Memory Stages thì sao?"
        )

        assert set(topics.guides) == {
            "interview-speaking",
            "typed-accuracy",
            "overdue-guard",
            "memory-stages",
        }

    def test_one_word_of_a_two_word_name_is_not_the_name(self):
        assert _resolver().named("How do I improve my memory?") == Topics()

    def test_an_id_and_a_name_typed_in_lowercase_both_count(self):
        resolver = _resolver()

        assert resolver.named("what does word_mastery do").guides == ("memory-stages",)
        assert resolver.named("is overdue guard on").guides == ("overdue-guard",)

    def test_a_one_word_name_counts_alone(self):
        assert _resolver().named("Cultivation?").code == ("plugins/p/cultivation",)


class TestCreate:
    def test_a_plugin_s_code_is_its_package_under_omnia(self):
        class Plugin:
            name = "Typing Accuracy"
            guide = "typed-accuracy"

        Plugin.__module__ = "omnia.plugins.grading.typed_accuracy"
        resolver = TopicResolver.create(
            Tokenizer(),
            features={"typed_accuracy": Plugin},
            samples={"interview-speaking": "Interview Speaking"},
        )

        topics = resolver.named("Interview Speaking with Typing Accuracy")

        assert topics.guides == ("interview-speaking", "typed-accuracy")
        assert topics.code == ("plugins/grading/typed_accuracy",)
