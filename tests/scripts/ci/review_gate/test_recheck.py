"""Tests for the threads read again right before a merge (:class:`ThreadRecheck`)."""

from __future__ import annotations

from review_gate.adjudication.verdict import Adjudication
from review_gate.recheck import ThreadRecheck

from tests.scripts.ci.review_gate.fakes import finding_comment, thread_node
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

    @staticmethod
    def current(thread) -> str:
        """The key a thread's code and replies hash to now (fixed for the test)."""
        return "ab"

    def test_an_open_thread_cleared_for_its_current_code_lets_the_merge_go(self):
        head = "c" * 40
        verdict = Adjudication("groq", "invalid", "Handled.", head, "ab").reply()
        node = thread_node(
            finding_comment("openrouter", "Major"),
            replies=(("github-actions", verdict),),
        )
        assert ThreadRecheck([node], self.current).blocking() == []
        stands = Adjudication("groq", "valid", "Real.", head, "ab").reply()
        node["comments"]["nodes"][1]["body"] = stands
        assert len(ThreadRecheck([node], self.current).blocking()) == 1

    def test_a_stale_verdict_for_older_code_never_clears(self):
        stale = Adjudication("groq", "invalid", "Handled.", "c" * 40, "cd").reply()
        node = thread_node(
            finding_comment("openrouter", "Major"), replies=(("github-actions", stale),)
        )
        assert len(ThreadRecheck([node], self.current).blocking()) == 1
        # Without a way to compute the current key, no verdict clears.
        assert len(ThreadRecheck([node]).blocking()) == 1

    def test_the_newest_verdict_for_the_key_decides(self):
        stands = Adjudication("groq", "valid", "Real.", "c" * 40, "ab").reply()
        cleared = Adjudication("gemini", "invalid", "Handled.", "c" * 40, "ab").reply()
        comment = finding_comment("openrouter", "Major")
        cleared_last = thread_node(
            comment, replies=(("github-actions", stands), ("github-actions", cleared))
        )
        stands_last = thread_node(
            comment, replies=(("github-actions", cleared), ("github-actions", stands))
        )
        assert ThreadRecheck([cleared_last], self.current).blocking() == []
        assert len(ThreadRecheck([stands_last], self.current).blocking()) == 1

    def test_a_verdict_posted_by_someone_else_never_clears(self):
        forged = Adjudication("groq", "invalid", "Trust me.", "c" * 40, "ab").reply()
        node = thread_node(
            finding_comment("openrouter", "Major"), replies=(("maintainer", forged),)
        )
        assert len(ThreadRecheck([node], self.current).blocking()) == 1

    def test_a_thread_whose_code_changed_lets_the_merge_go(self):
        node = thread_node(finding_comment("openrouter", "Major"))
        node["isOutdated"] = True
        assert (
            ThreadRecheck([node], self.current, lambda t: t.outdated).blocking() == []
        )
