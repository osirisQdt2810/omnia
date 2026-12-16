"""Tests for a merged PR's findings as debt items (:class:`TechDebtExporter`)."""

from __future__ import annotations

from tech_debt.collect import TechDebtExporter

from tests.scripts.ci.review_gate.fakes import finding_comment, thread_node
from tests.scripts.ci.review_gate.recorded import RecordedPullRequest
from tests.scripts.ci.tech_debt.recorded import recorded


def summary(items) -> list[tuple[str, str, str, str]]:
    return [(i.severity, i.source, i.where, i.title) for i in items]


class TestTheThreads:
    def test_only_open_non_blocking_coderabbit_threads_count(self):
        # Not the resolved Minor, the open Major (the gate blocks on it) or a person's thread.
        items = TechDebtExporter(7).threads(recorded("threads"))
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
        items = TechDebtExporter(7).bodies(recorded("reviews"))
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
        items = TechDebtExporter(7).bodies(recorded("current_reviews"), [])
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
        items = TechDebtExporter(7).bodies(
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
        items = TechDebtExporter(7).bodies(recorded("current_reviews"), threads)
        assert len(items) == 4


class TestALargeReviewsSeveritySections:
    def test_minor_and_trivial_entries_count_with_their_severity(self):
        # omnia-infer #65: the Majors block instead.
        reviews = RecordedPullRequest("severity_sections_major").reviews()
        items = TechDebtExporter(65).bodies(reviews, [])
        assert [(i.severity, i.where) for i in items] == [
            ("Minor", "src/omnia_infer/server/services/gateway/channel.py:217"),
            ("Minor", "contracts/http/v1/openapi.json:1544"),
            ("Trivial", "contracts/reference/go-agent/proxy.go:89"),
            # The architecture findings name no file.
            ("Minor", ""),
            ("Minor", ""),
            ("Trivial", ""),
            ("Trivial", ""),
            ("Trivial", ""),
        ]
        assert "— (no file) · Minor · coderabbit" in items[3].render()

    def test_an_entry_a_thread_holds_is_dropped(self):
        reviews = RecordedPullRequest("severity_sections_major").reviews()
        held = {
            "isResolved": True,
            "path": "contracts/reference/go-agent/proxy.go",
            "comments": {
                "nodes": [
                    {
                        "author": {"login": "coderabbitai"},
                        "body": "**Per-request transports prevent connection reuse and"
                        " leave idle engine sockets open.**",
                    }
                ]
            },
        }
        items = TechDebtExporter(65).bodies(reviews, [held])
        assert "contracts/reference/go-agent/proxy.go" not in {i.path for i in items}
        assert len(items) == 7


class TestTheClaudeReview:
    def test_each_shards_newest_review_counts_and_nothing_else(self):
        # The older "core" review is superseded; the markers and a person's comment are not
        # reviews.
        items = TechDebtExporter(7).claude(recorded("claude_comments"))
        assert [(i.severity, i.where) for i in items] == [
            ("Nit", "src/app/router.py:75"),
            ("Note", "docs/architecture.md:1206"),
            ("Note", "src/app/factory.py"),
            ("Note", "README.md"),
        ]
        assert {i.source for i in items} == {"claude"}
        assert items[0].url.endswith("#issuecomment-2")

    def test_a_delta_review_keeps_the_earlier_notes_on_files_it_did_not_review(self):
        comments = [
            claude_review(
                1, "src/app/pool.py:3", ["src/app/pool.py", "src/app/router.py"]
            ),
            claude_review(2, "src/app/router.py:9", ["src/app/router.py"], delta=True),
            claude_review(3, "src/app/router.py:12", ["src/app/router.py"], delta=True),
        ]
        items = TechDebtExporter(7).claude(comments)
        assert [(i.where, i.url[-1]) for i in items] == [
            ("src/app/pool.py:3", "1"),
            ("src/app/router.py:12", "3"),
        ]

    def test_a_full_review_replaces_every_earlier_note(self):
        # A force-push can drop a file from the PR: the full review that follows does not
        # list it, and its old note must not survive.
        comments = [
            claude_review(1, "src/app/pool.py:3", ["src/app/pool.py"]),
            claude_review(2, "src/app/router.py:9", ["src/app/router.py"]),
        ]
        items = TechDebtExporter(7).claude(comments)
        assert [i.where for i in items] == ["src/app/router.py:9"]

    def test_a_comment_by_the_shared_actions_bot_is_never_a_review(self):
        forged = dict(claude_review(1, "src/app/x.py:1", []))
        forged["user"] = {"login": "github-actions[bot]"}
        assert TechDebtExporter(7).claude([forged]) == []


def claude_review(number, note, reviewed, delta=False):
    return {
        "user": {"login": "claude[bot]"},
        "html_url": f"https://github.com/example/repo/pull/7#issuecomment-{number}",
        "body": (
            "## Claude review: core\n\n### Non-blocking notes\n\n"
            f"- `{note}` — a note.\n\n### Files reviewed\n\n"
            + ("Delta review from abc1234.\n\n" if delta else "")
            + "".join(f"- `{path}`\n" for path in reviewed)
            + "\nVERDICT: APPROVE\n"
        ),
    }


class TestTheWholePr:
    def test_every_source_once_per_id(self):
        threads = recorded("threads")
        items = TechDebtExporter(7).collect(
            threads + threads, recorded("reviews"), recorded("claude_comments")
        )
        assert len(items) == 3 + 4 + 4
        assert len({i.id for i in items}) == len(items)


class TestTheModelReviewThreads:
    """The gemini/groq/openrouter entries' inline findings, by their marker."""

    @staticmethod
    def node(source: str, severity: str, login="github-actions", resolved=False):
        return thread_node(
            finding_comment(source, severity), login=login, resolved=resolved
        )

    def test_open_minor_and_trivial_ones_count_with_their_source_and_severity(self):
        threads = [
            self.node("gemini", "Minor"),
            self.node("groq", "Trivial"),
            self.node("openrouter", "Major"),  # blocks the merge instead
            self.node("gemini", "Minor", resolved=True),
        ]
        items = TechDebtExporter(9).collect(threads, [], [])
        assert summary(items) == [
            ("Minor", "gemini", "app/users.py:5", "Problem on line 5"),
            ("Trivial", "groq", "app/users.py:5", "Problem on line 5"),
        ]
        assert items[0].url.endswith("#discussion_r5") and items[0].pr == 9

    def test_cubic_and_coderabbit_never_count_as_a_model_source(self):
        threads = [
            self.node("gemini", "Minor", login="cubic-dev-ai"),
            self.node("gemini", "Minor", login="cubic-dev-ai[bot]"),
            self.node("gemini", "Minor", login="coderabbitai"),
        ]
        assert TechDebtExporter(9).models(threads) == []

    def test_cubics_reviews_and_comments_are_not_read(self):
        cubic = {"login": "cubic-dev-ai[bot]"}
        reviews = [{"user": cubic, "body": "## Summary\n_🟡 Minor_ **Rename it.**"}]
        comments = [
            {
                "user": cubic,
                "body": "## Claude review\n### Non-blocking notes\n- `a.py` x",
            }
        ]
        assert TechDebtExporter(9).collect([], reviews, comments) == []

    def test_every_source_is_kept_by_default(self):
        assert set(TechDebtExporter.SOURCES) >= {"gemini", "groq", "openrouter"}


class TestCubicsThreads:
    def test_open_minor_and_unconfirmed_cubic_findings_count(self):
        from review_gate.adjudication.verdict import Adjudication

        from tests.scripts.ci.review_gate.sources.hosted.cubic.fakes import (
            cubic_thread,
        )

        unconfirmed = cubic_thread("P1: Retry drops a row.", line=8)
        confirmation = Adjudication("groq", "invalid", "Fine.", "a" * 40, "ab", True)
        unconfirmed["comments"]["nodes"].append(
            {"author": {"login": "github-actions"}, "body": confirmation.reply()}
        )
        ruled_out = cubic_thread("P1: Wrong.", line=9)
        ruling = Adjudication("groq", "invalid", "Not a bug.", "a" * 40, "ab")
        ruled_out["comments"]["nodes"].append(
            {"author": {"login": "github-actions"}, "body": ruling.reply()}
        )
        nodes = [
            cubic_thread("P2: Name is vague.", line=5),
            unconfirmed,
            ruled_out,
            cubic_thread("P0: Token logged.", line=10),
        ]
        items = TechDebtExporter(7).models(nodes)
        assert [(i.source, i.severity, i.line) for i in items] == [
            ("cubic", "Minor", "5"),
            ("cubic", "Minor", "8"),
        ]

    def test_a_later_ruling_does_not_mask_a_failed_confirmation(self):
        from review_gate.adjudication.verdict import Adjudication

        from tests.scripts.ci.review_gate.sources.hosted.cubic.fakes import (
            cubic_thread,
        )

        thread = cubic_thread("P1: Retry drops a row.", line=8)
        for verdict in (
            Adjudication("groq", "invalid", "Fine.", "a" * 40, "ab", True),
            Adjudication("gemini", "valid", "It stands.", "a" * 40, "cd"),
        ):
            thread["comments"]["nodes"].append(
                {"author": {"login": "github-actions"}, "body": verdict.reply()}
            )
        items = TechDebtExporter(7).models([thread])
        assert [(i.severity, i.line) for i in items] == [("Minor", "8")]

    def test_cubic_is_an_exported_source(self):
        assert "cubic" in TechDebtExporter.SOURCES
