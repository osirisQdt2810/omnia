"""Tests for CodeRabbit's verdict on one head commit (:class:`CodeRabbitReading`)."""

from __future__ import annotations

from review_gate.coderabbit.reading import CodeRabbitReading
from review_gate.outcome import APPROVE, BLOCKING

from tests.scripts.ci.review_gate.recorded import SINCE, RecordedPullRequest


def reading(name: str, since=SINCE) -> CodeRabbitReading:
    return CodeRabbitReading(*RecordedPullRequest(name).reading_args(), since)


class TestTheVerdict:
    def test_a_head_skipped_by_config_blocks_at_once(self):
        outcome = reading("skipped_by_config").judge()
        assert outcome.verdict == BLOCKING
        assert outcome.reason.startswith("config:")

    def test_paused_reviews_block_at_once(self):
        pr = RecordedPullRequest("no_activity")
        notice = {
            "user": {"login": "coderabbitai[bot]"},
            "body": f"> [!NOTE]\n> ## Reviews paused\n> \n> commit {pr.head}\n",
        }
        args = list(pr.reading_args())
        args[3] = [notice]
        outcome = CodeRabbitReading(*args).judge()
        assert outcome.verdict == BLOCKING and outcome.reason.startswith("config:")

    def test_a_pause_naming_the_head_by_its_short_sha_blocks(self):
        pr = RecordedPullRequest("no_activity")
        notice = {
            "user": {"login": "coderabbitai[bot]"},
            "body": f"> ## Reviews paused\n> \n> - **Commit**: [{pr.head[:7]}](<link>)\n",
        }
        args = list(pr.reading_args())
        args[3] = [notice]
        assert CodeRabbitReading(*args).judge().verdict == BLOCKING

    def test_a_pause_about_another_commit_is_ignored(self):
        pr = RecordedPullRequest("no_activity")
        notice = {
            "user": {"login": "coderabbitai[bot]"},
            "updated_at": "2026-12-10T14:00:00Z",
            "body": "> ## Reviews paused\n> \n> - **Commit**: [0a1b2c3](<link>)\n",
        }
        args = list(pr.reading_args())
        args[3] = [notice]
        assert CodeRabbitReading(*args, SINCE).judge() is None

    def test_an_outage_with_older_open_threads_blocks(self):
        # Unavailable falls through only when nothing known is still open.
        outcome = reading("rate_limit_open_major").judge()
        assert outcome.verdict == BLOCKING
        assert "Rate limit exceeded" in outcome.reason
        assert [f.severity for f in outcome.findings] == ["Major"]

    def test_no_files_to_review_counts_as_reviewed_not_skipped(self):
        # A push with nothing reviewable (a merge of main): the open threads still decide.
        outcome = reading("nothing_new_open_critical").judge()
        assert outcome.verdict == BLOCKING
        assert not outcome.reason.startswith("config:")
        assert [f.severity for f in outcome.findings] == ["Critical"]

    def test_an_open_minor_thread_blocks_and_is_listed(self):
        # Resolved threads and Trivial ones do not count.
        outcome = reading("reviewed_unresolved_minor").judge()
        assert outcome.verdict == BLOCKING
        (finding,) = outcome.findings
        assert (finding.severity, finding.title) == ("Minor", "Typo in the docstring.")
        assert finding.url.endswith("#discussion_r101")
        assert finding.where == "scripts/ci/review_gate/coderabbit/reading.py:40"

    def test_an_outdated_open_major_still_blocks(self):
        outcome = reading("outdated_major").judge()
        assert outcome.verdict == BLOCKING
        assert outcome.findings[0].where.endswith("(outdated)")
        assert outcome.findings[0].commit == "0a1b2c3"

    def test_all_threads_resolved_approves(self):
        assert reading("all_resolved").judge().verdict == APPROVE

    def test_nitpicks_and_other_peoples_threads_approve(self):
        assert reading("nitpick_only").judge().verdict == APPROVE

    def test_a_clean_walkthrough_for_the_head_counts_where_there_is_no_check(self):
        assert reading("no_check_clean_walkthrough").judge().verdict == APPROVE

    def test_a_rate_limit_notice_falls_through(self):
        outcome = reading("rate_limit").judge()
        assert outcome is not None and not outcome.decided
        assert "Rate limit exceeded" in outcome.reason

    def test_in_progress_and_no_activity_are_pending(self):
        assert reading("in_progress").judge() is None
        assert reading("no_activity").judge() is None

    def test_a_review_of_an_older_head_is_pending(self):
        # The older commit's review, its walkthrough and an empty thread-reply "review" of the
        # head say nothing about the head; neither does a thread left open on it.
        assert reading("older_head").judge() is None


class TestTheDetails:
    def test_in_progress_is_seen_from_the_check_or_the_walkthrough(self):
        assert reading("in_progress").in_progress()
        pr = RecordedPullRequest("in_progress")
        args = list(pr.reading_args())
        args[1] = (
            []
        )  # no check run: the walkthrough's "processing" note naming the head
        assert CodeRabbitReading(*args).in_progress()
        assert not reading("no_activity").in_progress()

    def test_a_failed_check_is_an_outage(self):
        pr = RecordedPullRequest("in_progress")
        args = list(pr.reading_args())
        args[1] = [dict(args[1][0], status="completed", conclusion="failure")]
        outcome = CodeRabbitReading(*args).judge()
        assert not outcome.decided and "failure" in outcome.reason

    def test_an_old_limit_notice_not_naming_the_head_is_ignored(self):
        assert reading("rate_limit", since=None).judge() is None

    def test_headings_about_rate_limits_or_upgrades_are_not_notices(self):
        # The older head's walkthrough: "Adds a rate limiter", "## Upgrade notes".
        pr = RecordedPullRequest("older_head")
        args = list(pr.reading_args())
        args[2] = []
        assert CodeRabbitReading(*args, SINCE).judge() is None
