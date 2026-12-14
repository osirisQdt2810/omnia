"""Tests for the ONE PR review a model source posts per head (:class:`Publisher`)."""

from __future__ import annotations

from review_gate.findings.finding import RawFinding
from review_gate.publish.review import PostedReview, Publisher, ReviewStats
from review_gate.publish.thread import LlmThread

from tests.scripts.ci.review_gate.fakes import (
    HEAD,
    OLD,
    PATH,
    posted_review,
    thread_node,
)

FINDINGS = [
    RawFinding(PATH, 5, "Critical", "SQL *injection*", "Use a parameter."),
    RawFinding(PATH, 8, "Minor", "Empty list", "Guard it."),
]


class TestThePayload:
    def test_one_inline_comment_per_finding_on_the_right_side(self):
        payload = Publisher("gemini", "Gemini", "gemini-3.5-flash", HEAD).payload(
            FINDINGS, ReviewStats(requests=1, reviewed=(PATH,))
        )
        assert (payload["commit_id"], payload["event"]) == (HEAD, "COMMENT")
        first = payload["comments"][0]
        assert (first["path"], first["line"], first["side"]) == (PATH, 5, "RIGHT")
        assert first["body"].startswith("_🔴 Critical_ | gemini · `gemini-3.5-flash`")
        assert "**SQL injection**" in first["body"]

    def test_a_posted_comment_reads_back_as_its_finding(self):
        payload = Publisher("groq", "Groq", "gpt", HEAD).payload(
            FINDINGS, ReviewStats()
        )
        threads = [LlmThread(thread_node(c["body"])) for c in payload["comments"]]
        assert [(t.source, t.severity, t.title) for t in threads] == [
            ("groq", "Critical", "SQL injection"),
            ("groq", "Minor", "Empty list"),
        ]

    def test_the_summary_names_the_provider_the_model_and_the_coverage(self):
        stats = ReviewStats(
            requests=3,
            reviewed=(PATH,),
            skipped=(("uv.lock", "lock file"),),
            unreviewed=("big.py",),
            stopped="request cap (8) reached",
            off_diff=2,
            repeated=1,
            since=OLD,
        )
        body = Publisher("openrouter", "OpenRouter", "m:free", HEAD).body(
            FINDINGS, stats
        )
        assert (
            "**Provider:** OpenRouter · **Model:** `m:free` · **Requests:** 3" in body
        )
        assert (
            "Reviewed 1 file(s) (files changed since `bbbbbbb`): 1 Critical, 1 Minor."
            in body
        )
        assert "Dropped: 2 not on a diff line, 1 already reported." in body
        assert (
            "**Left to the next reviewer** (request cap (8) reached): 1 file(s),"
            " `big.py`." in body
        )
        assert f"<summary>Files reviewed (1)</summary>\n\n- `{PATH}`\n" in body
        assert "Skipped by rule: `uv.lock` (lock file)." in body
        marker = Publisher.MARKER.format(head=HEAD, source="openrouter")
        assert body.endswith(f'{marker}\n<!-- omnia-llm-files ["{PATH}"] -->')


class TestFindingItAgain:
    def test_only_the_gates_reviews_with_the_marker_count(self):
        reviews = [
            posted_review("gemini", OLD),
            {
                "user": {"login": "cubic-dev-ai[bot]"},
                "body": posted_review("groq")["body"],
            },
            {"user": {"login": "github-actions[bot]"}, "body": "## Review gate"},
            posted_review("groq"),
        ]
        assert Publisher.posted(reviews) == [
            PostedReview(OLD, "gemini"),
            PostedReview(HEAD, "groq"),
        ]

    def test_a_review_names_the_files_it_covered(self):
        payload = Publisher("gemini", "Gemini", "m", HEAD).payload(
            [], ReviewStats(reviewed=(PATH, "b.py"))
        )
        review = {"user": {"login": Publisher.AUTHOR}, "body": payload["body"]}
        assert Publisher.posted([review])[0].files == (PATH, "b.py")
