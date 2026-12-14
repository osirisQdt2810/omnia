"""Tests for the shared chain entry each provider subclasses (:class:`LlmReviewSource`)."""

from __future__ import annotations

from review_gate.chain import ReviewChain
from review_gate.llm.providers import SOURCES
from review_gate.llm.providers.gemini import GeminiSource
from review_gate.llm.source import LlmSettings
from review_gate.outcome import APPROVE, BLOCKING, Outcome
from review_gate.pull_request import ApiError

from tests.scripts.ci.review_gate.llm.fakes import (
    HEAD,
    OLD,
    PATH,
    FakePullRequest,
    FakeTransport,
    answer,
    finding,
    finding_comment,
    posted_review,
    recorded_answer,
    thread_node,
)

KEYS = {"GEMINI_API_KEY": "g", "GROQ_API_KEY": "q", "OPENROUTER_API_KEY": "o"}


def settings(**overrides) -> LlmSettings:
    return LlmSettings(**{"keys": KEYS, **overrides})


def gemini(pr: FakePullRequest, transport: FakeTransport, **options) -> GeminiSource:
    return GeminiSource(pr, HEAD, settings(**options), transport, sleep=lambda _: None)


class TestAReview:
    def test_a_review_is_posted_once_with_its_findings_as_threads(self):
        pr = FakePullRequest()
        outcome = gemini(pr, FakeTransport(recorded_answer("gemini")))()
        assert len(pr.posted) == 1
        assert [c["line"] for c in pr.posted[0]["comments"]] == [5, 8, 11]
        # Two Critical and one Major are now open threads: the entry blocks.
        assert outcome.verdict == BLOCKING
        assert outcome.reason.startswith(
            "Gemini (`gemini-3.5-flash`) reviewed aaaaaaa: 3 finding(s)"
        )
        assert len(outcome.findings) == 3
        assert outcome.summary.startswith("3 Critical/Major open")

    def test_only_minor_findings_approve(self):
        pr = FakePullRequest()
        outcome = gemini(
            pr, FakeTransport(answer({"findings": [finding(8, "Minor")]}))
        )()
        assert outcome.verdict == APPROVE
        assert "non-blocking open: 1 Minor (logged to Tech debt)" in outcome.summary

    def test_the_prompt_carries_the_pr_the_rules_and_the_numbered_diff(self):
        transport = FakeTransport(answer({"findings": []}))
        pr = FakePullRequest(rules="Never use shell=True.")
        gemini(pr, transport, rules="- Tests for new behaviour.")()
        user = transport.requests[0][2]["messages"][1]["content"]
        assert "Title: Add helpers" in user and "Adds a few helpers." in user
        assert "- Tests for new behaviour." in user and "Never use shell=True." in user
        assert f"### File: {PATH}" in user and "    2 + import subprocess" in user

    def test_a_model_override_is_sent(self):
        transport = FakeTransport(answer({"findings": []}))
        source = gemini(FakePullRequest(), transport, models={"gemini": "gemini-x"})
        outcome = source()
        assert transport.requests[0][2]["model"] == "gemini-x"
        assert "(`gemini-x`)" in outcome.reason


class TestSameHead:
    def test_a_rerun_reuses_its_own_review_and_asks_nothing(self):
        pr = FakePullRequest(
            reviews=[posted_review("gemini")],
            threads=[thread_node(finding_comment("gemini", "Major"))],
        )
        transport = FakeTransport()  # any request would fail the test
        outcome = gemini(pr, transport)()
        assert transport.requests == [] and pr.posted == []
        assert outcome.verdict == BLOCKING
        assert "already reviewed aaaaaaa (result reused)" in outcome.reason

    def test_a_rerun_after_the_thread_is_resolved_approves(self):
        pr = FakePullRequest(
            reviews=[posted_review("gemini")],
            threads=[thread_node(finding_comment("gemini", "Major"), resolved=True)],
        )
        assert gemini(pr, FakeTransport())().verdict == APPROVE

    def test_a_head_another_source_reviewed_falls_through_to_it(self):
        pr = FakePullRequest(reviews=[posted_review("groq")])
        outcome = gemini(pr, FakeTransport())()
        assert outcome.verdict is None
        assert outcome.reason == "`groq` already reviewed aaaaaaa"
        groq = SOURCES["groq"](pr, HEAD, settings(), FakeTransport())
        assert groq().verdict == APPROVE and pr.posted == []


class TestALaterHead:
    def test_only_the_files_changed_since_the_last_review_are_read(self):
        files = [
            {"filename": PATH, "status": "modified", "patch": "@@ -1 +1 @@\n-a\n+b"},
            {
                "filename": "app/other.py",
                "status": "modified",
                "patch": "@@ -1 +1 @@\n-a\n+b",
            },
        ]
        pr = FakePullRequest(
            files=files, reviews=[posted_review("gemini", OLD)], changed={PATH}
        )
        transport = FakeTransport(answer({"findings": []}))
        gemini(pr, transport)()
        user = transport.requests[0][2]["messages"][1]["content"]
        assert f"### File: {PATH}" in user and "app/other.py" not in user
        assert "(files changed since `bbbbbbb`)" in pr.posted[0]["body"]

    def test_nothing_changed_since_asks_and_posts_nothing(self):
        pr = FakePullRequest(reviews=[posted_review("gemini", OLD)], changed=set())
        transport = FakeTransport()
        outcome = gemini(pr, transport)()
        assert (
            outcome.verdict == APPROVE and pr.posted == [] and transport.requests == []
        )
        assert "no reviewable change since bbbbbbb" in outcome.reason

    def test_a_finding_already_open_is_not_posted_again(self):
        pr = FakePullRequest(threads=[thread_node(finding_comment("groq", "Minor"))])
        transport = FakeTransport(answer({"findings": [finding(5, "Major")]}))
        gemini(pr, transport)()
        assert pr.posted[0]["comments"] == []
        assert "1 already reported" in pr.posted[0]["body"]
        assert "Problem on line 5" in transport.requests[0][2]["messages"][1]["content"]


class TestFallThrough:
    def test_a_missing_secret_falls_through(self):
        outcome = GeminiSource(
            FakePullRequest(), HEAD, LlmSettings(), FakeTransport()
        )()
        assert (outcome.verdict, outcome.reason) == (None, "no GEMINI_API_KEY secret")

    def test_a_429_falls_through_with_its_reason(self):
        pr = FakePullRequest()
        outcome = gemini(
            pr, FakeTransport((429, {"error": {"message": "quota exceeded"}}))
        )()
        assert outcome.verdict is None and pr.posted == []
        assert outcome.reason.startswith(
            "rate limited or out of quota (429): quota exceeded"
        )

    def test_a_5xx_falls_through(self):
        outcome = gemini(
            FakePullRequest(), FakeTransport((500, {"error": {"message": "boom"}}))
        )()
        assert outcome.verdict is None and outcome.reason == "server error (500): boom"

    def test_malformed_output_is_retried_once(self):
        transport = FakeTransport(answer("Looks fine to me!"), answer({"findings": []}))
        pr = FakePullRequest()
        assert gemini(pr, transport)().verdict == APPROVE
        assert len(transport.requests) == 2
        assert "**Requests:** 2" in pr.posted[0]["body"]

    def test_malformed_output_twice_falls_through(self):
        transport = FakeTransport(answer("nope"), answer('{"result": 1}'))
        outcome = gemini(FakePullRequest(), transport)()
        assert outcome.verdict is None
        assert outcome.reason.startswith("malformed output after a retry")

    def test_an_open_major_from_an_earlier_review_still_blocks(self):
        pr = FakePullRequest(threads=[thread_node(finding_comment("groq", "Major"))])
        outcome = GeminiSource(pr, HEAD, LlmSettings(), FakeTransport())()
        assert outcome.verdict == BLOCKING
        assert (
            "Gemini cannot review this head (no GEMINI_API_KEY secret)"
            in outcome.reason
        )

    def test_unreadable_threads_keep_the_gate_blocking(self):
        class Down(FakePullRequest):
            def review_threads(self):
                raise ApiError("HTTP 502")

        outcome = GeminiSource(Down(), HEAD, LlmSettings(), FakeTransport())()
        assert outcome.verdict == BLOCKING and "could not be checked" in outcome.reason

    def test_every_model_failing_reaches_coderabbit(self):
        pr = FakePullRequest()
        reviewers = ReviewChain.builtin()
        reviewers["gemini"] = GeminiSource(
            pr, HEAD, settings(), FakeTransport((429, {}))
        )
        reviewers["groq"] = SOURCES["groq"](pr, HEAD, LlmSettings(), FakeTransport())
        reviewers["openrouter"] = SOURCES["openrouter"](
            pr, HEAD, settings(), FakeTransport((503, {"error": {"message": "down"}}))
        )
        reviewers["coderabbit"] = lambda: Outcome(APPROVE, "reviewed this head")
        result = ReviewChain("gemini,groq,openrouter,coderabbit,off").run(reviewers)
        assert (result.verdict, result.source) == (APPROVE, "coderabbit")
        assert [(entry, o.verdict) for entry, o in result.trail] == [
            ("gemini", None),
            ("groq", None),
            ("openrouter", None),
            ("coderabbit", APPROVE),
        ]
        assert result.trail[1][1].reason == "no GROQ_API_KEY secret"
        assert pr.posted == []


class TestBudget:
    def test_the_request_cap_leaves_the_rest_unreviewed_and_says_so(self):
        files = [
            {
                "filename": f"app/m{n}.py",
                "status": "added",
                "patch": "@@ -0,0 +1,300 @@\n"
                + "\n".join(f"+x{i} = {i}  # padding text here" for i in range(300)),
            }
            for n in range(3)
        ]
        pr = FakePullRequest(files=files)
        transport = FakeTransport(*[answer({"findings": []})] * 2)
        source = GeminiSource(pr, HEAD, settings(max_requests=2), transport)
        source.BUDGET = 14_000  # type: ignore[misc]  # several chunks
        assert source().verdict == APPROVE
        assert len(transport.requests) == 2
        assert "**Not reviewed**" in pr.posted[0]["body"]

    def test_a_review_that_cannot_be_posted_judges_its_own_findings(self):
        pr = FakePullRequest()
        pr.fail_post = True
        outcome = gemini(
            pr, FakeTransport(answer({"findings": [finding(5, "Critical")]}))
        )()
        assert outcome.verdict == BLOCKING
        assert "could not be posted" in outcome.reason


class TestSettings:
    def test_they_come_from_the_action_environment(self):
        found = LlmSettings.from_environment(
            {
                "GEMINI_API_KEY": "g",
                "GROQ_API_KEY": "",
                "REVIEW_MODELS": "gemini=gemini-x, OpenRouter = some/model:free,broken",
                "REVIEW_HOUSE_RULES": "- rule",
                "LLM_MAX_REQUESTS": "3",
                "LLM_MAX_MINUTES": "",
            }
        )
        assert dict(found.keys) == {"GEMINI_API_KEY": "g"}
        assert dict(found.models) == {
            "gemini": "gemini-x",
            "openrouter": "some/model:free",
        }
        assert (found.rules, found.max_requests, found.max_minutes) == ("- rule", 3, 6)
