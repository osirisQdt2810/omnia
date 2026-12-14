"""Tests for a posted model finding read back from GraphQL (:class:`LlmThread`)."""

from __future__ import annotations

from review_gate.publish.thread import LlmThread

from tests.scripts.ci.review_gate.fakes import PATH, finding_comment, thread_node


class TestOurs:
    def test_an_open_major_by_the_gate_blocks_and_names_its_source(self):
        thread = LlmThread(thread_node(finding_comment("groq", "Major")))
        assert (thread.open, thread.source, thread.severity) == (True, "groq", "Major")
        assert thread.title == "Problem on line 5"
        blocking = thread.blocking()
        assert blocking is not None
        assert (blocking.severity, blocking.where, blocking.commit) == (
            "Major",
            f"{PATH}:5",
            "aaaaaaa",
        )
        assert "from `groq`'s review of `aaaaaaa`" in blocking.render()

    def test_a_resolved_or_minor_one_does_not_block(self):
        assert (
            LlmThread(thread_node(finding_comment(), resolved=True)).blocking() is None
        )
        assert (
            LlmThread(thread_node(finding_comment(severity="Minor"))).blocking() is None
        )

    def test_it_lists_itself_for_the_prompt(self):
        thread = LlmThread(thread_node(finding_comment("gemini", "Minor"), line=8))
        assert thread.known() == f"{PATH}:8 [Minor] Problem on line 5"


class TestNotOurs:
    def test_a_job_comment_without_the_marker_is_not_a_finding(self):
        thread = LlmThread(thread_node("**Major** something", login="github-actions"))
        assert not thread.ours and thread.blocking() is None

    def test_cubic_coderabbit_or_a_person_copying_the_marker_is_not_one(self):
        for login in ("cubic-dev-ai", "cubic-dev-ai[bot]", "coderabbitai", "someone"):
            thread = LlmThread(thread_node(finding_comment(), login=login))
            assert not thread.ours and not thread.open and thread.blocking() is None

    def test_an_empty_thread_is_not_one(self):
        assert not LlmThread({"isResolved": False, "comments": {"nodes": []}}).ours


class TestReplies:
    def test_replies_and_answers_are_lists_of_tuples(self):
        node = thread_node(finding_comment(), replies=(("maintainer", "Not a bug."),))
        node["comments"]["nodes"][1]["authorAssociation"] = "OWNER"
        thread = LlmThread(node)
        assert thread.replies == [("maintainer", "Not a bug.")]
        assert thread.answers == [("maintainer", "OWNER", "Not a bug.")]
