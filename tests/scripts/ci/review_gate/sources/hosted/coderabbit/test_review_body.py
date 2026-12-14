"""Tests for the findings CodeRabbit lists only in a review body (:class:`ReviewBody`)."""

from __future__ import annotations

from collections import Counter

from review_gate.sources.hosted.coderabbit.review_body import BodyFinding, ReviewBody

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


class TestTheSeveritySections:
    """A large review (omnia-infer #65): only Critical stays inline; the rest is in the body."""

    def findings(self):
        return body("severity_sections_major", 0).findings()

    def test_every_section_entry_is_read_with_its_severity(self):
        counts = Counter((f.section, f.severity) for f in self.findings())
        assert counts == {
            ("major", "Major"): 21,
            ("minor", "Minor"): 2,
            # The one "Nitpick comments" entry labels itself Trivial: its own label wins.
            ("nitpick", "Trivial"): 1,
            ("architecture", "Minor"): 2,
            ("architecture", "Trivial"): 3,
        }
        assert self.findings()[0] == BodyFinding(
            "Major",
            "Read the draining state when the placement predicate runs.",
            "src/omnia_infer/inference/agents/coordinator/remote.py",
            "80",
            "major",
        )
        assert len(body("severity_sections_major", 0).blocking()) == 21

    def test_a_classification_label_before_the_title_is_not_the_title(self):
        text = (
            "<summary>Major comments: 2</summary><blockquote>\n"
            "<summary>app/auth.py: 2</summary><blockquote>\n\n"
            "`10-10`: **Major** · **Security**\n\n"
            "**Sensitive Data Exposure**\n\n"
            "**The token is written to the log.**\n\nIt leaks credentials.\n\n"
            "`20-20`: **Major** · **Security**\n\n"
            "**Sensitive Data Exposure**\n\n"
            "**The password is echoed back.**\n\nIt leaks too.\n"
        )
        titles = [f.title for f in ReviewBody(text).findings()]
        assert titles == [
            "The token is written to the log.",
            "The password is echoed back.",
        ]

    def test_advisory_architecture_findings_name_no_file(self):
        advisory = [f for f in self.findings() if f.section == "architecture"]
        assert {(f.path, f.line) for f in advisory} == {("", "")}
        assert (
            advisory[1].title
            == "A place accepted before drain may still finish starting."
        )


class TestTheArchitectureReview:
    def test_each_row_is_read_with_its_badge_and_first_sentence(self):
        # omnia #382: "### Architecture review (3)", one row per finding, no file.
        findings = body("architecture_major", 1).findings()
        assert [(f.severity, f.section, f.path) for f in findings] == [
            ("Major", "architecture", ""),
            ("Minor", "architecture", ""),
            ("Trivial", "architecture", ""),
        ]
        assert findings[0].title == (
            "Disabling carried approvals alone would not protect the current Claude run."
        )


class TestTheKey:
    def test_markup_case_and_a_closing_period_are_ignored(self):
        assert ReviewBody.key("a.py", "Use `x`  now.") == ReviewBody.key(
            "a.py", "use x now"
        )
        assert ReviewBody.key("a.py", "Use x.") != ReviewBody.key("b.py", "Use x.")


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
