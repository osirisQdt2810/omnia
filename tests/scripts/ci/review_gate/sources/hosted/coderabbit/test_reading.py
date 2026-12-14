"""Tests for CodeRabbit's verdict on one head commit (:class:`CodeRabbitReading`)."""

from __future__ import annotations

import re

from review_gate.sources.hosted.coderabbit.reading import CodeRabbitReading
from review_gate.verdict.outcome import APPROVE, BLOCKING

from tests.scripts.ci.review_gate.fakes import finding_comment, thread_node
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

    def test_an_open_minor_thread_does_not_block(self):
        # Only Critical and Major block; Minor, Trivial and resolved threads do not.
        outcome = reading("reviewed_unresolved_minor").judge()
        assert outcome.verdict == APPROVE
        assert outcome.findings == ()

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

    def test_a_major_outside_the_diff_in_the_review_body_blocks(self):
        # No thread to resolve: the finding is only in the head review's body.
        outcome = reading("outside_diff_major").judge()
        assert outcome.verdict == BLOCKING
        assert [(f.severity, f.where) for f in outcome.findings] == [
            ("Major", "scripts/ci/review_shards.py:236 (outside-diff)")
        ]
        assert outcome.findings[0].url.endswith("#pullrequestreview-9")
        assert outcome.findings[0].commit == "4f2c9a1"

    def test_a_body_finding_with_no_severity_is_shown_but_never_blocks(self):
        outcome = reading("outside_diff_major").judge()
        assert [(n.severity, n.where, n.commit) for n in outcome.notes] == [
            ("Outside diff (no severity)", "scripts/ci/review_plan.py:61", "")
        ]
        pr = RecordedPullRequest("outside_diff_major")
        args = list(pr.reading_args())
        # The same body in the current format: the entry's meta line carries no severity.
        label = re.compile(r"<strong><picture>.*?</picture> Major</strong> · ")
        args[2] = [dict(r, body=label.sub("", r["body"])) for r in args[2]]
        outcome = CodeRabbitReading(*args).judge()
        assert outcome.verdict == APPROVE
        assert len(outcome.notes) == 2 and outcome.findings == ()

    def test_majors_listed_only_in_a_large_reviews_body_block(self):
        # omnia-infer #65: "Major comments: 21" in the body, no thread at all.
        outcome = reading("severity_sections_major").judge()
        assert outcome.verdict == BLOCKING
        assert outcome.reason == "21 unresolved Critical/Major CodeRabbit finding(s)"
        assert outcome.summary == (
            "21 Critical/Major open: 21 Major findings in the review body;"
            " non-blocking open: 4 Minor, 4 Trivial (logged to Tech debt)"
        )
        assert outcome.findings[0].where == (
            "src/omnia_infer/inference/agents/coordinator/remote.py:80"
        )

    def test_a_major_architecture_finding_blocks(self):
        # omnia #382's newest review: a Major architecture row, three Minor threads.
        outcome = reading("architecture_major").judge()
        assert outcome.verdict == BLOCKING
        assert [(f.severity, f.where) for f in outcome.findings] == [
            ("Major", "(architecture)")
        ]
        assert outcome.summary == (
            "1 Critical/Major open: 1 Major finding in the review body; non-blocking open:"
            " 4 Minor, 1 Trivial (logged to Tech debt)"
        )

    def test_a_major_listed_again_after_an_unlabelled_copy_still_blocks(self):
        # Two reviews of the head list the same finding: first with no severity, then Major.
        pr = RecordedPullRequest("outside_diff_major")
        args = list(pr.reading_args())
        label = re.compile(r"<strong><picture>.*?</picture> Major</strong> · ")
        first = dict(args[2][0], id=8, body=label.sub("", args[2][0]["body"]))
        args[2] = [first] + args[2]
        outcome = CodeRabbitReading(*args).judge()
        assert outcome.verdict == BLOCKING
        assert [f.severity for f in outcome.findings] == ["Major"]

    def body_major_with_a_thread(self, resolved: bool, severity: str = "Major"):
        pr = RecordedPullRequest("outside_diff_major")
        args = list(pr.reading_args())
        args[4] = args[4] + [
            {
                "isResolved": resolved,
                "isOutdated": False,
                "path": "scripts/ci/review_shards.py",
                "line": 12,
                "comments": {
                    "nodes": [
                        {
                            "author": {"login": "coderabbitai"},
                            "body": f"**<picture></picture> {severity}** · **Category**\n\n"
                            "**Generated shard IDs can overwrite configured ones.**",
                            "url": "https://github.com/example/repo/pull/7#discussion_r9",
                        }
                    ]
                },
            }
        ]
        return CodeRabbitReading(*args).judge()

    def test_a_body_major_an_open_thread_holds_counts_once(self):
        outcome = self.body_major_with_a_thread(resolved=False)
        assert outcome.verdict == BLOCKING
        assert [f.where for f in outcome.findings] == ["scripts/ci/review_shards.py:12"]
        assert outcome.summary.startswith("1 Critical/Major open: 1 Major in a thread;")

    def test_a_resolved_thread_never_clears_a_body_major_still_listed(self):
        outcome = self.body_major_with_a_thread(resolved=True)
        assert outcome.verdict == BLOCKING
        assert outcome.summary.startswith(
            "1 Critical/Major open: 1 Major finding in the review body;"
        )

    def test_an_open_minor_thread_never_hides_a_body_major(self):
        outcome = self.body_major_with_a_thread(resolved=False, severity="Minor")
        assert outcome.verdict == BLOCKING
        assert outcome.summary.startswith(
            "1 Critical/Major open: 1 Major finding in the review body;"
        )

    def test_a_non_blocking_body_entry_a_resolved_thread_holds_is_its(self):
        pr = RecordedPullRequest("outside_diff_major")
        args = list(pr.reading_args())
        args[4] = args[4] + [
            {
                "isResolved": True,
                "path": "scripts/ci/review_plan.py",
                "comments": {
                    "nodes": [
                        {
                            "author": {"login": "coderabbitai"},
                            "body": "**Use raw paths for `git diff` comparisons.**",
                        }
                    ]
                },
            }
        ]
        assert CodeRabbitReading(*args).judge().notes == ()

    def test_it_stays_blocking_while_the_newest_review_body_lists_it(self):
        # A later head with no new review body (e.g. nothing to review): still listed.
        pr = RecordedPullRequest("outside_diff_major")
        args = list(pr.reading_args())
        args[0] = "1" * 40
        args[1] = [dict(args[1][0], head_sha=args[0])]
        assert CodeRabbitReading(*args).judge().verdict == BLOCKING

    def test_a_review_of_a_later_head_that_no_longer_lists_it_clears_it(self):
        pr = RecordedPullRequest("outside_diff_major")
        args = list(pr.reading_args())
        later = "1" * 40
        args[0] = later
        args[1] = [dict(args[1][0], head_sha=later)]
        args[2] = args[2] + [
            dict(args[2][0], id=12, commit_id=later, body="## Actionable comments\n")
        ]
        assert CodeRabbitReading(*args).judge().verdict == APPROVE

    def test_the_older_review_body_layout_blocks_on_critical_only(self):
        # The newest body is the head's older-layout one; the Major in the review of an
        # earlier commit is no longer listed, so it no longer counts.
        outcome = reading("legacy_outside_diff_critical").judge()
        assert outcome.verdict == BLOCKING
        assert [(f.severity, f.where) for f in outcome.findings] == [
            ("Critical", "src/app/tokens.py:130 (outside-diff)")
        ]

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


class TestOtherReviewers:
    """Cubic (on trial) and the model review entries never count as CodeRabbit findings."""

    def test_a_cubic_or_model_major_thread_does_not_block_coderabbits_verdict(self):
        pr = RecordedPullRequest("all_resolved")
        args = list(pr.reading_args())
        args[4] = [
            thread_node(
                "**<picture></picture> Major** · **Bug**\n\n**Fix it.**",
                login="cubic-dev-ai",
            ),
            thread_node(finding_comment("gemini", "Major")),
        ]
        args[2] = args[2] + [
            {
                "user": {"login": "cubic-dev-ai[bot]"},
                "commit_id": pr.head,
                "body": "Major issue",
            }
        ]
        outcome = CodeRabbitReading(*args, SINCE).judge()
        assert outcome.verdict == APPROVE and outcome.findings == ()
