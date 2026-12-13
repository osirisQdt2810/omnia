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
    def test_non_blocking_and_severity_less_body_findings_count(self):
        # The Major and Critical outside-diff entries block instead; a person's review is
        # never read.
        items = FindingCollector(7).bodies(recorded("reviews"))
        assert summary(items) == [
            (
                "Outside diff (no severity)",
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


class TestTheCurrentBodyFormat:
    """CodeRabbit's current body: entries with a category and an effort but no severity."""

    def test_entries_without_a_thread_are_labelled_by_their_section(self):
        items = FindingCollector(7).bodies(recorded("current_reviews"), [])
        assert summary(items)[:2] == [
            (
                "Actionable (no severity)",
                "coderabbit",
                "src/app/queue.py:88",
                "Keep the queue bounded.",
            ),
            (
                "Outside diff (no severity)",
                "coderabbit",
                "src/app/preview.py:133",
                "Bind Enter in the preview input.",
            ),
        ]
        assert all("Unlabelled" not in i.severity for i in items)

    def test_an_entry_with_a_thread_of_the_same_path_and_title_is_dropped(self):
        # One matches an open thread (its title in backticks there), one a resolved thread:
        # the thread is the source of truth, so neither comes back through the body.
        items = FindingCollector(7).bodies(
            recorded("current_reviews"), recorded("threads")
        )
        assert [i.title for i in items] == [
            "Keep the queue bounded.",
            "Bind Enter in the preview input.",
        ]

    def test_a_persons_thread_does_not_hide_a_body_entry(self):
        threads = [
            dict(
                node,
                comments={
                    "nodes": [
                        dict(c, author={"login": "someone"})
                        for c in node["comments"]["nodes"]
                    ]
                },
            )
            for node in recorded("threads")
        ]
        items = FindingCollector(7).bodies(recorded("current_reviews"), threads)
        assert len(items) == 4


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

    def test_a_delta_review_keeps_the_earlier_notes_on_files_it_did_not_review(self):
        def review(number, note, reviewed):
            return {
                "user": {"login": "claude[bot]"},
                "html_url": f"https://github.com/example/repo/pull/7#issuecomment-{number}",
                "body": (
                    "## Claude review: core\n\n### Non-blocking notes\n\n"
                    f"- `{note}` — a note.\n\n### Files reviewed\n\n"
                    + "".join(f"- `{path}`\n" for path in reviewed)
                    + "\nVERDICT: APPROVE\n"
                ),
            }

        comments = [
            review(1, "src/app/pool.py:3", ["src/app/pool.py", "src/app/router.py"]),
            review(2, "src/app/router.py:9", ["src/app/router.py"]),
            review(3, "src/app/router.py:12", ["src/app/router.py"]),
        ]
        items = FindingCollector(7).claude(comments)
        assert [(i.where, i.url[-1]) for i in items] == [
            ("src/app/pool.py:3", "1"),
            ("src/app/router.py:12", "3"),
        ]


class TestTheWholePr:
    def test_every_source_once_per_id(self):
        threads = recorded("threads")
        items = FindingCollector(7).collect(
            threads + threads, recorded("reviews"), recorded("claude_comments")
        )
        assert len(items) == 3 + 4 + 4
        assert len({i.id for i in items}) == len(items)
