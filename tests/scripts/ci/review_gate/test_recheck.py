"""Tests for the threads read again right before a merge (:class:`ThreadRecheck`)."""

from __future__ import annotations

from review_gate.llm.adjudication.verdict import Adjudication
from review_gate.recheck import ThreadRecheck

from tests.scripts.ci.review_gate.llm.fakes import finding_comment, thread_node
from tests.scripts.ci.review_gate.recorded import RecordedPullRequest


class TestTheRecheck:
    def test_an_open_coderabbit_major_blocks(self):
        threads = RecordedPullRequest("outdated_major").review_threads()
        assert [f.severity for f in ThreadRecheck(threads).blocking()] == ["Major"]

    def test_an_open_model_critical_blocks_and_a_resolved_one_does_not(self):
        threads = [
            thread_node(finding_comment("gemini", "Critical")),
            thread_node(finding_comment("groq", "Major"), resolved=True),
            thread_node(finding_comment("groq", "Minor")),
        ]
        assert [f.severity for f in ThreadRecheck(threads).blocking()] == ["Critical"]

    def test_cubic_and_people_never_block(self):
        threads = [
            thread_node(finding_comment(), login="cubic-dev-ai"),
            thread_node("_🟠 Major_ | **Fix**", login="someone"),
        ]
        assert ThreadRecheck(threads).blocking() == []

    def test_resolved_threads_let_the_merge_go(self):
        threads = RecordedPullRequest("all_resolved").review_threads()
        assert ThreadRecheck(threads).blocking() == []

    def test_an_open_model_thread_ruled_invalid_on_the_head_lets_the_merge_go(self):
        head = "c" * 40
        verdict = Adjudication("groq", "invalid", "Handled.", head).reply()
        node = thread_node(
            finding_comment("openrouter", "Major"),
            replies=(("github-actions", verdict),),
        )
        assert ThreadRecheck([node]).blocking() == []
        stands = Adjudication("groq", "valid", "Real.", head).reply()
        node["comments"]["nodes"][1]["body"] = stands
        assert len(ThreadRecheck([node]).blocking()) == 1
