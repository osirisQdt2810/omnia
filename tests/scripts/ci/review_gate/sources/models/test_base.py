"""Tests for the shared chain entry each provider subclasses (:class:`ModelSource`)."""

from __future__ import annotations

from review_gate.adjudication.adjudicator import Adjudicator
from review_gate.adjudication.audit import ResolutionAudit
from review_gate.adjudication.verdict import Adjudication
from review_gate.chain import ReviewChain
from review_gate.publish.review import Publisher, ReviewStats
from review_gate.publish.thread import LlmThread
from review_gate.pull_request import ApiError
from review_gate.sources.models.base import LlmSettings
from review_gate.sources.models.coverage import ReviewCoverage
from review_gate.sources.models.providers import SOURCES
from review_gate.sources.models.providers.gemini import GeminiSource
from review_gate.verdict.outcome import APPROVE, BLOCKING, Outcome
from review_gate.verdict.report import GateReport

from tests.scripts.ci.review_gate.fakes import (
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
            "Gemini (`gemini-3.5-flash`) reviewed aaaaaaa: 1 file(s), 3 finding(s)"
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

    def test_a_review_command_after_the_review_asks_again_in_full(self):
        earlier = {**posted_review("gemini"), "submitted_at": "2026-12-14T10:00:00Z"}
        pr = FakePullRequest(reviews=[earlier])
        transport = FakeTransport(answer({"findings": []}))
        gemini(pr, transport, fresh_since="2026-12-14T11:00:00Z")()
        assert len(transport.requests) == 1 and len(pr.posted) == 1

    def test_a_head_another_source_reviewed_falls_through_to_it(self):
        pr = FakePullRequest(reviews=[posted_review("groq")])
        outcome = gemini(pr, FakeTransport())()
        assert outcome.verdict is None
        assert outcome.reason == "`groq` already reviewed aaaaaaa"
        groq = SOURCES["groq"](pr, HEAD, settings(), FakeTransport())
        assert groq().verdict == APPROVE and pr.posted == []


class TestResolvedFindings:
    """A PR whose author resolved every model blocker with a "not a defect" reply."""

    REPLY = ("maintainer", "Not a defect.")

    def pr(self) -> FakePullRequest:
        unrelated = "@@ -40,3 +40,3 @@\n a\n-b\n+c\n d\n"
        return FakePullRequest(
            reviews=[posted_review("openrouter")],
            threads=[
                thread_node(
                    finding_comment(source, "Major"),
                    resolved=True,
                    line=line,
                    replies=(self.REPLY,),
                    commit=OLD,
                )
                for source, line in (("openrouter", 5), ("groq", 8))
            ],
            compares={
                OLD: [{"filename": PATH, "status": "modified", "patch": unrelated}]
            },
        )

    def run(self, pr: FakePullRequest, *answers) -> tuple[Outcome, list[str]]:
        transports = {name: FakeTransport(*answers) for name in SOURCES}
        sources = {
            name: SOURCES[name](
                pr, HEAD, settings(), transports[name], sleep=lambda _: None
            )
            for name in ("openrouter", "groq", "gemini")
        }
        audit = ResolutionAudit(pr, HEAD, Adjudicator(list(sources.values())))
        for source in sources.values():
            source.audit = audit
        outcome = sources["openrouter"]()
        asked = [n for n, t in transports.items() for _ in t.requests]
        return outcome, asked

    def test_resolving_without_a_fix_still_blocks_when_the_adjudicator_says_valid(
        self,
    ):
        pr = self.pr()
        valid = answer({"verdict": "valid", "reason": "Real."})
        outcome, asked = self.run(pr, valid)
        # openrouter's finding is judged by groq, groq's by openrouter: never their own.
        assert sorted(asked) == ["groq", "openrouter"]
        assert outcome.verdict == BLOCKING
        assert len(outcome.findings) == 2
        assert "2 resolved Critical/Major model finding(s) still blocking" in (
            outcome.reason
        )
        assert all(
            "resolved without a fix; still blocking: finding stands" in f.status
            for f in outcome.findings
        )
        assert len(pr.replies) == 2

    def test_an_invalid_verdict_clears_and_the_rerun_asks_nothing(self):
        pr = self.pr()
        invalid = answer({"verdict": "invalid", "reason": "Handled."})
        outcome, _ = self.run(pr, invalid)
        assert outcome.verdict == APPROVE
        for node in pr.threads:
            body = next(b for t, b in pr.replies if t == node["id"])
            node["comments"]["nodes"].append(
                {"author": {"login": "github-actions"}, "body": body, "url": ""}
            )
        rerun, asked = self.run(pr)  # any request would fail the test
        assert rerun.verdict == APPROVE and asked == []

    def test_an_open_thread_ruled_invalid_on_the_head_no_longer_blocks(self):
        # The bot could not resolve it (a refused mutation): the verdict still stands.
        pr = self.pr()
        keys = ResolutionAudit(pr, HEAD, Adjudicator([]))
        for node in pr.threads:
            key = keys.key(LlmThread(node))
            verdict = Adjudication("groq", "invalid", "Handled.", HEAD, key).reply()
            node["isResolved"] = False
            node["comments"]["nodes"].append(
                {"author": {"login": "github-actions"}, "body": verdict, "url": ""}
            )
        outcome, asked = self.run(pr)
        assert outcome.verdict == APPROVE and asked == []

    def test_the_report_names_every_source_with_findings(self):
        pr = self.pr()
        outcome, _ = self.run(pr, answer({"verdict": "valid", "reason": "Real."}))
        chain = ReviewChain("cubic,coderabbit,openrouter,groq,gemini,off")
        result = chain.run({"openrouter": lambda: outcome})
        text = GateReport(result, HEAD, chain.entries).markdown()
        assert "**Source:** `openrouter+groq`" in text
        assert "still blocking: finding stands (adjudicator groq): Real." in text


class TestChangedCode:
    def test_an_open_finding_whose_code_changed_never_blocks(self):
        node = thread_node(finding_comment("groq", "Major"))
        node["isOutdated"] = True
        pr = FakePullRequest(reviews=[posted_review("gemini")], threads=[node])
        source = gemini(pr, FakeTransport())
        source.audit = ResolutionAudit(pr, HEAD, Adjudicator([]))
        assert source().verdict == APPROVE


class TestTheDailyQuota:
    def test_openrouters_free_daily_quota_falls_through(self):
        from review_gate.sources.models.providers.openrouter import OpenRouterSource

        quota = (
            429,
            {"error": {"message": "Rate limit exceeded: free-models-per-day."}},
        )
        source = OpenRouterSource(
            FakePullRequest(),
            HEAD,
            settings(),
            FakeTransport(quota),
            sleep=lambda _: None,
        )
        outcome = source()
        assert outcome.verdict is None
        assert "free-models-per-day" in outcome.reason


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


def padded(name: str, lines: int = 300) -> dict:
    """An added file of ``lines`` lines of about 30 characters each."""
    body = "\n".join(f"+x{i} = {i}  # padding text here" for i in range(lines))
    return {
        "filename": name,
        "status": "added",
        "patch": f"@@ -0,0 +1,{lines} @@\n{body}",
    }


class Small(GeminiSource):
    """Gemini with a small context, so a few files need several requests."""

    CONTEXT_TOKENS = 5_000
    TOKENS_PER_MINUTE = 0
    #: The whole budget for the diff: these tests pin how hunks are packed.
    DIFF_SHARE = 1.0


class Paced(GeminiSource):
    """Gemini with a per-minute limit that one request of ~15 000 characters nearly fills."""

    CONTEXT_TOKENS = 100_000
    TOKENS_PER_MINUTE = 12_000
    MAX_TOKENS = 1_000
    DIFF_SHARE = 1.0


class FakeClock:
    """A clock that a fake sleep moves on."""

    def __init__(self) -> None:
        self.now = 0.0
        self.slept: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


class TestPacking:
    def test_the_budget_is_the_context_or_the_minute_less_the_answer(self):
        assert SOURCES["gemini"].budget() == 600_000
        assert SOURCES["groq"].budget() == (8_000 - 3_000) * 3
        assert SOURCES["openrouter"].budget() == 180_000
        assert Paced.budget() == (12_000 - 1_000) * 3

    def test_many_files_share_one_request_when_they_fit(self):
        files = [padded(f"app/m{n}.py", 40) for n in range(12)]
        transport = FakeTransport(answer({"findings": []}))
        pr = FakePullRequest(files=files)
        assert gemini(pr, transport)().verdict == APPROVE
        assert len(transport.requests) == 1
        user = transport.requests[0][2]["messages"][1]["content"]
        assert all(f"### File: app/m{n}.py" in user for n in range(12))
        assert "Reviewed 12 file(s)" in pr.posted[0]["body"]

    def test_every_request_stays_within_the_budget(self):
        files = [padded(f"app/m{n}.py") for n in range(3)]
        transport = FakeTransport(*[answer({"findings": []})] * 10)
        source = Small(FakePullRequest(files=files), HEAD, settings(), transport)
        source()
        assert len(transport.requests) > 1
        for _, _, body in transport.requests:
            size = sum(len(m["content"]) for m in body["messages"])
            assert size <= Small.budget()

    def test_requests_are_paced_to_the_minute_limit(self):
        files = [padded(f"app/m{n}.py") for n in range(4)]
        clock = FakeClock()
        transport = FakeTransport(*[answer({"findings": []})] * 4)
        source = Paced(
            FakePullRequest(files=files),
            HEAD,
            settings(),
            transport,
            clock=clock,
            sleep=clock.sleep,
        )
        assert source().verdict == APPROVE
        assert len(transport.requests) == 2
        assert clock.slept == [60.0]


class TestHandoff:
    def chain(self, pr, gemini_transport, groq_transport, **options):
        coverage = ReviewCoverage()
        reviewers = ReviewChain.builtin()
        reviewers["gemini"] = Small(
            pr, HEAD, settings(**options), gemini_transport, coverage=coverage
        )
        reviewers["groq"] = SOURCES["groq"](
            pr,
            HEAD,
            settings(),
            groq_transport,
            sleep=lambda _: None,
            coverage=coverage,
        )
        reviewers["coderabbit"] = lambda: Outcome(APPROVE, "never asked")
        return ReviewChain("gemini,groq,coderabbit,off").run(
            reviewers, relay=SOURCES.keys()
        )

    def test_the_request_cap_hands_the_rest_to_the_next_source(self):
        files = [padded(f"app/m{n}.py") for n in range(3)]
        pr = FakePullRequest(files=files)
        many = [answer({"findings": []})] * 20
        result = self.chain(
            pr, FakeTransport(*many), FakeTransport(*many), max_requests=1
        )
        gemini_body, groq_body = (p["body"] for p in pr.posted)
        assert "**Left to the next reviewer** (request cap (1) reached)" in gemini_body
        assert "source=gemini" in gemini_body and "source=groq" in groq_body
        assert (result.verdict, result.source) == (APPROVE, "gemini+groq")
        assert [entry for entry, _ in result.trail] == ["gemini", "groq"]
        assert result.outcome.coverage.startswith("Reviewed 3 of 3 files (by gemini: ")
        assert not result.partial

    def test_a_quota_error_part_way_posts_what_was_done_and_hands_on(self):
        files = [padded(f"app/m{n}.py") for n in range(3)]
        pr = FakePullRequest(files=files, texts={"app/m0.py": "import sqlite3"})
        gemini_answers = FakeTransport(
            answer({"findings": [finding(1, "Major", path="app/m0.py")]}),
            (429, {"error": {"message": "quota exceeded"}}),
        )
        result = self.chain(
            pr, gemini_answers, FakeTransport(*[answer({"findings": []})] * 20)
        )
        assert len(pr.posted) == 2
        assert "rate limited or out of quota (429)" in pr.posted[0]["body"]
        # Gemini's Major is still open: the merged decision blocks.
        assert result.verdict == BLOCKING and len(result.outcome.findings) == 1
        assert not result.partial

    def test_files_left_after_the_last_model_source_are_a_partial_review(self):
        files = [padded(f"app/m{n}.py") for n in range(3)]
        pr = FakePullRequest(files=files)
        result = self.chain(
            pr,
            FakeTransport(answer({"findings": []})),
            FakeTransport((429, {"error": {"message": "daily quota"}})),
            max_requests=1,
        )
        assert result.verdict == APPROVE and result.partial
        assert result.source == "gemini"
        assert [entry for entry, _ in result.trail] == ["gemini", "groq"]
        assert result.outcome.left == ("app/m1.py", "app/m2.py")
        assert result.outcome.coverage.startswith(
            "Reviewed 1 of 3 files (by gemini: 1)"
        )

    def test_a_rerun_reuses_both_reviews_and_asks_nothing(self):
        files = [padded(f"app/m{n}.py") for n in range(3)]
        pr = FakePullRequest(files=files)
        many = [answer({"findings": []})] * 20
        self.chain(pr, FakeTransport(*many), FakeTransport(*many), max_requests=1)
        again = self.chain(pr, FakeTransport(), FakeTransport(), max_requests=1)
        assert len(pr.posted) == 2
        # Gemini's reuse already counts Groq's review: nothing is left to hand on.
        assert again.source == "gemini" and not again.partial
        assert "(result reused)" in again.outcome.reason
        assert again.outcome.coverage == "Reviewed 3 of 3 files (by gemini: 1, groq: 2)"

    def test_a_later_head_reviews_what_the_earlier_one_left(self):
        files = [padded(f"app/m{n}.py", 20) for n in range(3)]
        earlier = Publisher("gemini", "Gemini", "m", OLD).payload(
            [], ReviewStats(reviewed=("app/m0.py", "app/m1.py"))
        )
        pr = FakePullRequest(
            files=files,
            reviews=[{"user": {"login": Publisher.AUTHOR}, "body": earlier["body"]}],
            changed={"app/m0.py"},
        )
        transport = FakeTransport(answer({"findings": []}))
        gemini(pr, transport)()
        user = transport.requests[0][2]["messages"][1]["content"]
        assert "### File: app/m0.py" in user and "### File: app/m2.py" in user
        assert "app/m1.py" not in user


class TestBudget:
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


class TestPrecisionGuards:
    def test_a_hallucinated_finding_is_dropped_and_counted(self):
        pr = FakePullRequest()
        made_up = finding(5, "Critical", quote='re.compile(r"ueux.*?‼‼")')
        outcome = gemini(pr, FakeTransport(answer({"findings": [made_up]})))()
        assert outcome.verdict == APPROVE and pr.posted[0]["comments"] == []
        assert "Dropped: 1 unverifiable" in pr.posted[0]["body"]

    def test_an_unconfirmed_major_is_posted_as_minor_and_approves(self):
        from review_gate.adjudication.confirm import Confirmer

        from tests.scripts.ci.review_gate.adjudication.test_adjudicator import (
            FakeJudge,
        )

        pr = FakePullRequest()
        source = gemini(pr, FakeTransport(answer({"findings": [finding(5, "Major")]})))
        no = '{"verdict": "invalid", "reason": "The value is validated above."}'
        source.confirmer = Confirmer([FakeJudge("groq", no)])
        outcome = source()
        (comment,) = pr.posted[0]["comments"]
        assert comment["body"].startswith("_🟡 Minor_")
        assert "`groq` did not confirm it" in comment["body"]
        assert outcome.verdict == APPROVE
        assert "gemini: 1 unconfirmed" in outcome.precision

    def test_requests_ask_deterministically(self):
        transport = FakeTransport(answer({"findings": []}))
        gemini(FakePullRequest(), transport)()
        body = transport.requests[0][2]
        assert body["temperature"] == 0
        assert "### Current file: app/users.py" in body["messages"][1]["content"]
