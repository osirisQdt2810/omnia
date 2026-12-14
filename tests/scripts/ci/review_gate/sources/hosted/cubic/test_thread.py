"""Tests for one inline Cubic finding (:class:`CubicThread`), on real threads."""

from __future__ import annotations

from review_gate.sources.hosted.cubic.thread import CubicThread

from tests.scripts.ci.review_gate.fakes import finding_comment, thread_node
from tests.scripts.ci.review_gate.sources.hosted.cubic.fakes import (
    cubic_thread,
    recorded_threads,
)


class TestCubicThread:
    def test_a_real_thread_is_read(self):
        resolved, open_one, *_ = map(CubicThread, recorded_threads())
        assert open_one.ours and open_one.open and resolved.resolved
        assert (open_one.source, open_one.level, open_one.severity) == (
            "cubic",
            "P2",
            "Minor",
        )
        assert open_one.confidence == 9
        assert open_one.title.startswith("This checks only `omnia-kernels`")
        assert open_one.path == "tests/test_build_wheels.py"

    def test_an_open_p1_blocks_and_a_low_confidence_one_does_not(self):
        sure = CubicThread(cubic_thread("P1: Data is lost on retry."))
        unsure = CubicThread(cubic_thread("P1: Maybe racy.", confidence=3))
        assert sure.blocking() is not None and sure.blocking().reviewer == "`cubic`"
        assert unsure.blocking() is None and unsure.severity == "Minor"

    def test_other_authors_threads_are_not_cubics(self):
        assert not CubicThread(thread_node(finding_comment())).ours


class TestTheQuote:
    def test_the_last_line_of_the_file_context_is_the_quote(self):
        node = cubic_thread("P1: Drops the row.")
        node["comments"]["nodes"][0]["body"] += (
            "\n\n<details>\n<summary>Prompt for AI agents</summary>\n\n```text\n"
            "<file context>\n@@ -1,3 +1,4 @@\n def save(row):\n"
            "+    retry(row)\n+    db.drop(row)\n</file context>\n```\n\n</details>"
        )
        assert CubicThread(node).quote == "    db.drop(row)"

    def test_no_file_context_is_no_quote(self):
        assert CubicThread(cubic_thread("P1: Drops the row.")).quote == ""
