"""Tests for a merged PR's findings as debt items (:class:`FindingCollector`)."""

from __future__ import annotations

from tech_debt.collect import FindingCollector

from tests.scripts.ci.tech_debt.recorded import recorded


def summary(items) -> list[tuple[str, str, str, str]]:
    return [(i.severity, i.source, i.where, i.title) for i in items]


class TestTheThreads:
    def test_only_open_non_blocking_coderabbit_threads_count(self):
        # Not the resolved Minor, the open Major (the gate blocks on it) or a person's thread.
        items = FindingCollector(7).threads(recorded("threads"))
        assert summary(items) == [
            (
                "Minor",
                "coderabbit",
                "src/app/pool.py:305",
                "Apply `lane_depth` to warm-up jobs.",
            ),
            ("Trivial", "coderabbit", "src/app/relay.py:40", "Name the magic number."),
            ("Minor", "coderabbit", "src/app/gone.py:3", "In a file deleted since."),
        ]
        assert items[0].url.endswith("#discussion_r301") and items[0].pr == 7


class TestTheReviewBodies:
    def test_non_blocking_and_unlabelled_body_findings_count(self):
        # The Major and Critical outside-diff entries block instead; a person's review is
        # never read.
        items = FindingCollector(7).bodies(recorded("reviews"))
        assert summary(items) == [
            (
                "Unlabelled",
                "coderabbit",
                "scripts/ci/review_plan.py:61",
                "Use raw paths for git diff comparisons.",
            ),
            (
                "Nitpick",
                "coderabbit",
                "src/app/relay.py:132",
                "Use constant-time oldest-entry removal.",
            ),
            ("Minor", "coderabbit", "src/app/tokens.py:150", "Name the grace period."),
            (
                "Nitpick",
                "coderabbit",
                "tests/test_tokens.py:12",
                "Put the test in a class.",
            ),
        ]
        assert items[0].url.endswith("#pullrequestreview-9")
        assert items[2].url.endswith("#pullrequestreview-11")


class TestTheClaudeReview:
    def test_each_shards_newest_review_counts_and_nothing_else(self):
        # The older "core" review is superseded; the markers and a person's comment are not
        # reviews.
        items = FindingCollector(7).claude(recorded("claude_comments"))
        assert [(i.severity, i.where) for i in items] == [
            ("Nit", "src/app/router.py:75"),
            ("Note", "docs/architecture.md:1206"),
            ("Note", "src/app/factory.py"),
            ("Note", "README.md"),
        ]
        assert {i.source for i in items} == {"claude"}
        assert items[0].url.endswith("#issuecomment-2")


class TestTheWholePr:
    def test_every_source_once_per_id(self):
        threads = recorded("threads")
        items = FindingCollector(7).collect(
            threads + threads, recorded("reviews"), recorded("claude_comments")
        )
        assert len(items) == 3 + 4 + 4
        assert len({i.id for i in items}) == len(items)
