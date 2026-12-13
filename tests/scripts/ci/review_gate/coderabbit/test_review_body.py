"""Tests for the findings CodeRabbit lists only in a review body (:class:`ReviewBody`)."""

from __future__ import annotations

from review_gate.coderabbit.review_body import BodyFinding, ReviewBody

from tests.scripts.ci.review_gate.recorded import RecordedPullRequest


def body(name: str, index: int) -> ReviewBody:
    return ReviewBody(RecordedPullRequest(name).reviews()[index]["body"])


class TestTheCurrentLayout:
    def test_outside_diff_and_nitpick_entries_are_read_and_threads_skipped(self):
        assert body("outside_diff_major", 0).findings() == [
            BodyFinding(
                "Major",
                "Generated shard IDs can overwrite configured ones.",
                "scripts/ci/review_shards.py",
                "236",
                "outside-diff",
            ),
            BodyFinding(
                "",
                "Use raw paths for git diff comparisons.",
                "scripts/ci/review_plan.py",
                "61",
                "outside-diff",
            ),
            BodyFinding(
                "Nitpick",
                "Use constant-time oldest-entry removal.",
                "src/app/relay.py",
                "132",
                "nitpick",
            ),
        ]

    def test_only_a_critical_or_major_label_blocks(self):
        blocking = body("outside_diff_major", 0).blocking()
        assert [f.path for f in blocking] == ["scripts/ci/review_shards.py"]

    def test_an_entry_without_a_severity_is_named_by_its_section(self):
        findings = body("outside_diff_major", 0).findings()
        assert [f.label for f in findings] == [
            "Major",
            "Outside diff (no severity)",
            "Nitpick",
        ]
        assert body("outside_diff_major", 0).unlabelled() == [findings[1]]

    def test_entries_straight_under_the_actionable_heading_are_read(self):
        text = (
            "## Actionable comments\n\n<dl><dd>\n<ol>\n"
            "<li><div><strong>Keep the queue bounded.</strong></div>\n"
            "<div><code>src/app/queue.py</code>, lines <code>88</code> · <strong>🎯"
            " Functional Correctness</strong> · <strong>⚡ Quick win</strong></div>\n"
            "</li>\n</ol>\n</dd></dl>\n"
        )
        (finding,) = ReviewBody(text).findings()
        assert (finding.section, finding.label) == (
            "actionable",
            "Actionable (no severity)",
        )


class TestTheOlderLayout:
    def test_sections_files_labels_and_titles_are_read(self):
        assert body("legacy_outside_diff_critical", 1).findings() == [
            BodyFinding(
                "Critical",
                "Check previous digests before adopting a token.",
                "src/app/tokens.py",
                "130",
                "outside-diff",
            ),
            BodyFinding(
                "Minor",
                "Name the grace period.",
                "src/app/tokens.py",
                "150",
                "outside-diff",
            ),
            BodyFinding(
                "Nitpick",
                "Put the test in a class.",
                "tests/test_tokens.py",
                "12",
                "nitpick",
            ),
        ]


class TestNothingToRead:
    def test_an_empty_or_plain_body_has_no_findings(self):
        assert ReviewBody("").findings() == []
        assert ReviewBody("## Actionable comments\n\nNone.").findings() == []
