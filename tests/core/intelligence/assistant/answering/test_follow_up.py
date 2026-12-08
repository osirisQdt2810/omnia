"""A question read with its thread: whether it follows, its topics, what it carries, the history."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.answering.follow_up import (
    FollowUp,
    ThreadFocus,
)
from omnia.core.intelligence.assistant.answering.prompting import ContextBudget, Turn
from omnia.core.intelligence.assistant.knowledge import (
    GuideSource,
    Passage,
    SourceRef,
    Topic,
    TopicResolver,
    Topics,
)
from omnia.core.intelligence.assistant.knowledge.knowledge_base import KnowledgeBase
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer
from tests.core.intelligence.assistant.corpus import write_guides

_CODE = Passage(
    id="code:plugins/reviewing/auto_flip/timing.py#1.0",
    ref=SourceRef(
        "code", "plugins/reviewing/auto_flip", "plugins/reviewing/auto_flip/timing.py",
        1, "timing", "timing.py",
    ),
    language="en",
    text="def question_delay(): the question timer starts when the question appears",
)  # fmt: skip


class _Code:
    def passages(self):
        return [_CODE]

    def fingerprint(self):
        return "1"


@pytest.fixture
def knowledge(tmp_path):
    knowledge = KnowledgeBase(
        [GuideSource(write_guides(tmp_path))], Tokenizer(), code=[_Code()]
    )
    knowledge.ensure_built()
    return knowledge


@pytest.fixture
def follow_up(knowledge):
    topics = TopicResolver(
        knowledge.tokenizer,
        [
            Topic(("Auto Flip",), "auto-flip", "plugins/reviewing/auto_flip"),
            Topic(("Overdue Guard",), "overdue-guard", "plugins/grading/overdue_guard"),
        ],
    )
    return FollowUp(knowledge, topics)


def _timer(knowledge) -> str:
    return knowledge.search("question timer Ctrl+J", k=1)[0].passage.id


def _auto_flip(knowledge, answer="The question timer starts when it appears. [S1]"):
    return Turn("How does Auto Flip work?", answer, True, (_timer(knowledge), _CODE.id))


def _read(follow_up, question, history, language="en", budget=None):
    return follow_up.read(
        question, history, language=language, budget=budget or ContextBudget()
    )


class TestWhetherItFollows:
    def test_a_first_question_is_read_alone(self, follow_up):
        focus = _read(follow_up, "How does Auto Flip work?", ())

        assert not focus.follows and focus.topics.guides == ("auto-flip",)

    @pytest.mark.parametrize(
        "question",
        [
            "Can I pause it?",
            "Nó có hiện trên màn hình không?",
            "And the delay?",
            "What is 'question timer' for?",
            "why?",
        ],
    )
    def test_a_question_pointing_back_follows(self, follow_up, knowledge, question):
        focus = _read(follow_up, question, (_auto_flip(knowledge),))

        assert focus.follows
        assert focus.topics.guides[0] == "auto-flip"
        assert "plugins/reviewing/auto_flip" in focus.topics.code
        assert "How does Auto Flip work?" in focus.context

    def test_a_question_naming_another_feature_is_a_new_topic(
        self, follow_up, knowledge
    ):
        focus = _read(
            follow_up, "And what does Overdue Guard do?", (_auto_flip(knowledge),)
        )

        assert not focus.follows
        assert focus.topics.guides == ("overdue-guard",)
        assert focus.carried == () and focus.context == ""

    def test_a_question_naming_the_thread_s_feature_again_follows(
        self, follow_up, knowledge
    ):
        focus = _read(
            follow_up, "Does Auto Flip pause the timer?", (_auto_flip(knowledge),)
        )

        assert focus.follows and focus.topics.guides == ("auto-flip",)

    def test_an_unrelated_question_pointing_nowhere_is_read_alone(
        self, follow_up, knowledge
    ):
        focus = _read(
            follow_up,
            "How do I sync my collection between two computers?",
            (_auto_flip(knowledge),),
        )

        assert not focus.follows and focus.topics == Topics()


class TestWhatItCarries:
    def test_the_last_answer_s_code_first_then_its_guides(self, follow_up, knowledge):
        focus = _read(follow_up, "Can I pause it?", (_auto_flip(knowledge),))

        assert [p.ref.kind for p in focus.carried] == ["code", "guide"]

    def test_at_most_the_budget_s_share(self, follow_up, knowledge):
        budget = ContextBudget(carried=1)

        focus = _read(
            follow_up, "Can I pause it?", (_auto_flip(knowledge),), budget=budget
        )

        assert focus.carried == (_CODE,)

    def test_a_guide_in_the_question_s_language(self, follow_up, knowledge):
        focus = _read(
            follow_up, "Nó có tạm dừng được không?", (_auto_flip(knowledge),), "vi"
        )

        assert focus.carried[-1].language == "vi"

    def test_the_cited_titles_join_the_thread_s_words(self, follow_up, knowledge):
        focus = _read(follow_up, "Can I pause it?", (_auto_flip(knowledge),))

        assert _CODE.ref.label in focus.context


class TestTheHistory:
    def test_markers_go_they_named_another_turn_s_sources(self, follow_up, knowledge):
        focus = _read(follow_up, "Can I pause it?", (_auto_flip(knowledge),))

        assert focus.history[0].answer == "The question timer starts when it appears."

    def test_a_long_answer_keeps_its_first_line_and_the_lines_asked_about(
        self, follow_up, knowledge
    ):
        lines = ["Auto Flip reviews for you. [S1]"]
        lines += [
            f"- Filler line {n} about nothing in particular. [S2]" for n in range(30)
        ]
        lines += ["- The question timer pauses with Ctrl+J. [S1]"]
        turn = _auto_flip(knowledge, "\n".join(lines))
        budget = ContextBudget(history_chars=300)

        focus = _read(
            follow_up, "What does 'question timer' do?", (turn,), budget=budget
        )

        shown = focus.history[0]
        assert len(shown.question) + len(shown.answer) <= 300
        assert shown.answer.splitlines()[0] == "Auto Flip reviews for you."
        assert "- The question timer pauses with Ctrl+J." in shown.answer

    def test_two_turns_share_the_budget(self, follow_up, knowledge):
        long = "x " * 600
        turns = (_auto_flip(knowledge, long), _auto_flip(knowledge, long))

        focus = _read(follow_up, "why?", turns, budget=ContextBudget(history_chars=400))

        assert sum(len(t.question) + len(t.answer) for t in focus.history) <= 400
        assert all(t.answer for t in focus.history)


class TestLean:
    def test_a_follow_up_s_search_naming_nothing_stays_on_the_thread(
        self, follow_up, knowledge
    ):
        focus = _read(follow_up, "Can I pause it?", (_auto_flip(knowledge),))

        pool = focus.lean(knowledge.guide_pool(3), Topics())
        code = focus.lean(knowledge.code_pool(3), Topics(), code=True)

        assert pool.named[0] == "auto-flip" and pool.on_topic and pool.context
        assert code.named[0] == "plugins/reviewing/auto_flip"

    def test_a_search_naming_a_feature_searches_that(self, follow_up, knowledge):
        focus = _read(follow_up, "Can I pause it?", (_auto_flip(knowledge),))

        pool = focus.lean(knowledge.guide_pool(3), Topics(("overdue-guard",)))

        assert pool.named == ("overdue-guard",)
        assert not pool.on_topic and pool.context == ""

    def test_a_question_that_does_not_follow_changes_nothing(self, knowledge):
        pool = ThreadFocus().lean(knowledge.guide_pool(3), Topics())

        assert pool.named == () and not pool.on_topic and pool.context == ""
