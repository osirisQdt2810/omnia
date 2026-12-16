"""Tests for how each source's findings fared (:class:`PrecisionTally`)."""

from __future__ import annotations

from review_gate.adjudication.verdict import Adjudication
from review_gate.publish.review import PostedReview, Publisher, ReviewStats
from review_gate.publish.thread import LlmThread
from review_gate.verdict.precision import PrecisionTally

from tests.scripts.ci.review_gate.fakes import HEAD, finding_comment, thread_node


def thread(source, resolved=False, verdict=None, confirmation=False) -> LlmThread:
    replies = ()
    if verdict:
        ruling = Adjudication("x", verdict, "r", HEAD, confirmation=confirmation)
        replies = (("github-actions", ruling.reply()),)
    node = thread_node(finding_comment(source), resolved=resolved, replies=replies)
    return LlmThread(node)


class TestPrecisionTally:
    def test_every_kind_is_counted_per_source(self):
        reviews = [
            PostedReview(HEAD, "openrouter", unverifiable=2, unconfirmed=1),
            PostedReview(HEAD, "groq"),
        ]
        threads = [
            thread("openrouter", resolved=True, verdict="invalid"),
            thread("openrouter", resolved=True),
            thread("groq", resolved=True, verdict="valid"),
        ]
        tally = PrecisionTally.count(reviews, threads, fixed=lambda t: True)
        assert tally.text() == (
            "openrouter: 2 unverifiable, 1 unconfirmed, 1 not a defect, 1 fixed"
            " · groq: 1 fixed"
        )

    def test_a_resolved_threads_failed_confirmation_still_counts(self):
        # The caller counts open threads' confirmations as it judges them, not resolved ones.
        threads = [
            thread("openrouter", resolved=True, verdict="invalid", confirmation=True),
            thread("openrouter", verdict="invalid", confirmation=True),
        ]
        tally = PrecisionTally.count([], threads, lambda t: False, confirmations=False)
        assert tally.text() == "openrouter: 1 unconfirmed"

    def test_a_source_with_nothing_to_count_says_none(self):
        tally = PrecisionTally.count(
            [PostedReview(HEAD, "gemini")], [], lambda t: False
        )
        assert tally.text() == "gemini: none"
        assert PrecisionTally.count([], [], lambda t: False).text() == ""

    def test_a_posted_review_carries_its_counts(self):
        review = Publisher("groq", "Groq", "m", HEAD)
        body = review.body([], ReviewStats(unverifiable=3, unconfirmed=2))
        assert "Dropped: 3 unverifiable" in body
        assert "Posted as Minor: 2 Critical/Major finding(s)" in body
        (posted,) = Publisher.posted(
            [{"user": {"login": Publisher.AUTHOR}, "body": body}]
        )
        assert (posted.unverifiable, posted.unconfirmed) == (3, 2)
