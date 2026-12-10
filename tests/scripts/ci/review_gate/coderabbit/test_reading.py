"""Tests for CodeRabbit's verdict on one head commit (:class:`CodeRabbitReading`)."""

from __future__ import annotations

from scripts.ci.review_gate.coderabbit.reading import CodeRabbitReading
from scripts.ci.review_gate.outcome import APPROVE, BLOCKING
from tests.scripts.ci.review_gate.recorded import SINCE, RecordedPullRequest


def reading(name: str, since=SINCE) -> CodeRabbitReading:
    pr = RecordedPullRequest(name)
    return CodeRabbitReading(
        pr.head, pr.reviews(), pr.review_comments(), pr.issue_comments(), since
    )


class TestTheVerdict:
    def test_a_full_review_with_a_minor_blocks_and_lists_it(self):
        # CodeRabbit's current layout: a badge image, then "Minor**" in bold.
        outcome = reading("full_review_minor").judge()
        assert outcome.verdict == BLOCKING
        (finding,) = outcome.findings
        assert (finding.severity, finding.title) == ("Minor", "Typo in the docstring.")
        assert finding.url.endswith("#discussion_r8105")
        assert finding.where == "scripts/ci/review_gate/coderabbit/reading.py:12"

    def test_a_major_comment_blocks(self):
        outcome = reading("major_comment").judge()
        assert outcome.verdict == BLOCKING
        assert [f.severity for f in outcome.findings] == ["Major"]

    def test_a_clean_full_review_approves(self):
        outcome = reading("clean_full_review").judge()
        assert outcome.verdict == APPROVE
        assert "no actionable" in outcome.reason

    def test_nitpicks_only_approve(self):
        # Its title starts "Minor:" in bold: a title, not a label.
        outcome = reading("nitpick_only").judge()
        assert outcome.verdict == APPROVE
        assert outcome.findings == ()

    def test_a_rate_limit_notice_falls_through(self):
        outcome = reading("rate_limit").judge()
        assert outcome is not None and not outcome.decided
        assert "Rate limit exceeded" in outcome.reason

    def test_nothing_yet_is_pending(self):
        assert reading("timeout").judge() is None

    def test_a_review_of_an_older_commit_is_ignored(self):
        # Its Major comment (moved forward to the head by GitHub), its clean walkthrough and a
        # reply quoting the label all belong to another commit; CodeRabbit's answer in that
        # thread is filed as an empty review of the head, which reviews nothing.
        assert reading("older_commit").judge() is None


class TestTheDetails:
    def test_a_critical_label_blocks(self):
        pr = RecordedPullRequest("major_comment")
        comment = dict(pr.review_comments()[0])
        comment["body"] = comment["body"].replace("🟠 Major", "🔴 Critical")
        outcome = CodeRabbitReading(pr.head, pr.reviews(), [comment], []).judge()
        assert [f.severity for f in outcome.findings] == ["Critical"]

    def test_a_bold_label_blocks(self):
        pr = RecordedPullRequest("nitpick_only")
        comment = dict(
            pr.review_comments()[0], body="** Major**\n\n**Leaks the token.**\n"
        )
        outcome = CodeRabbitReading(pr.head, pr.reviews(), [comment], []).judge()
        assert outcome.verdict == BLOCKING

    def test_comments_by_people_are_not_coderabbits(self):
        pr = RecordedPullRequest("major_comment")
        comment = dict(pr.review_comments()[0], user={"login": "someone"})
        outcome = CodeRabbitReading(pr.head, pr.reviews(), [comment], []).judge()
        assert outcome.verdict == APPROVE

    def test_an_old_limit_notice_not_naming_the_head_is_ignored(self):
        assert reading("rate_limit", since=None).judge() is None

    def test_a_summary_about_rate_limits_is_not_a_limit_notice(self):
        # The walkthrough's summary says "Adds a rate limiter": prose, not a notice.
        assert reading("older_commit").judge() is None

    def test_a_heading_about_an_upgrade_is_not_a_limit_notice(self):
        # Notices are callouts (``> ## Rate limit exceeded``); a heading is a topic.
        pr = RecordedPullRequest("timeout")
        walkthrough = {
            "user": {"login": "coderabbitai[bot]"},
            "updated_at": "2026-12-10T15:20:00Z",
            "body": "## Upgrade dependency\n\nBumps the paused worker.\n",
        }
        assert CodeRabbitReading(pr.head, [], [], [walkthrough], SINCE).judge() is None


class TestReviewedBefore:
    def test_a_review_of_an_older_commit_counts(self):
        assert reading("older_commit").reviewed_before()

    def test_nothing_or_only_the_head_does_not(self):
        assert not reading("timeout").reviewed_before()
        assert not reading("clean_full_review").reviewed_before()


class TestTheReviewBody:
    def test_a_major_listed_only_in_the_body_blocks(self):
        # Not anchored to a changed line: no inline comment, only a body item. The design note
        # (architecture row) and the inline Trivial do not count.
        outcome = reading("outside_diff_major").judge()
        assert outcome.verdict == BLOCKING
        (finding,) = outcome.findings
        assert (finding.severity, finding.title) == (
            "Major",
            "The retry loop never gives up.",
        )
        assert finding.url.endswith("#pullrequestreview-9104")

    def test_body_items_of_inline_comments_are_not_counted_twice(self):
        assert len(reading("full_review_minor").judge().findings) == 1

    def test_the_older_outside_diff_layout_blocks(self):
        pr = RecordedPullRequest("nitpick_only")
        review = dict(pr.reviews()[0])
        review["body"] = (
            "**Actionable comments posted: 0**\n\n<details>\n<summary>⚠️ Outside diff range "
            "comments (1)</summary>\n\n`12-14`: **Unbounded retry.** _⚠️ Potential issue_ | "
            "_🟠 Major_\n\n</details>\n<details>\n<summary>🧹 Nitpick comments (1)</summary>\n"
            "`30`: **Name it.** _🧹 Nitpick_ | _🔵 Trivial_\n</details>\n"
        )
        outcome = CodeRabbitReading(pr.head, [review], [], []).judge()
        assert outcome.verdict == BLOCKING
        assert [f.title for f in outcome.findings] == ["Unbounded retry."]
