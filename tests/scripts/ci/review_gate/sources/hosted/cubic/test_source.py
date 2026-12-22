"""Tests for the ``cubic`` chain entry (:class:`CubicSource`)."""

from __future__ import annotations

from review_gate.adjudication.adjudicator import Adjudicator
from review_gate.adjudication.audit import ResolutionAudit
from review_gate.adjudication.confirm import Confirmer
from review_gate.chain import ReviewChain
from review_gate.sources.hosted.cubic.source import CubicSource
from review_gate.verdict.outcome import APPROVE, BLOCKING

from tests.scripts.ci.review_gate.adjudication.test_adjudicator import FakeJudge
from tests.scripts.ci.review_gate.sources.hosted.cubic.fakes import (
    HEAD,
    RECORDED,
    CubicPullRequest,
    cubic_thread,
    recorded_threads,
)

REAL = '{"verdict": "valid", "reason": "The retry drops the row."}'
FALSE = '{"verdict": "invalid", "reason": "The row is written before the retry."}'


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def cubic(pr: CubicPullRequest, *judges: FakeJudge, wait: float = 900) -> CubicSource:
    clock = FakeClock()
    audit = ResolutionAudit(pr, HEAD, Adjudicator(judges)) if judges else None
    confirmer = Confirmer(judges) if judges else None
    return CubicSource(
        pr,
        HEAD,
        wait=wait,
        interval=30,
        clock=clock,
        sleep=clock.sleep,
        audit=audit,
        confirmer=confirmer,
    )


class TestTheRequest:
    def test_a_review_of_the_head_is_read_without_asking(self):
        pr = CubicPullRequest(reviews=[RECORDED["review"]], threads=recorded_threads())
        outcome = cubic(pr)()
        assert pr.comments == []
        assert outcome.verdict == APPROVE  # its open findings are P2: Tech debt
        assert outcome.reason.startswith(
            f"Cubic reviewed {HEAD[:7]}: 7 issues found across 95 files"
        )

    def test_cubic_is_asked_once_per_head_and_its_review_awaited(self):
        pr = CubicPullRequest(answers=True)
        outcome = cubic(pr)()
        (request,) = pr.comments
        assert request["body"].startswith("@cubic-dev-ai review this pull request")
        assert f"cubic-request head={HEAD}" in request["body"]
        assert outcome.verdict == APPROVE

    def test_a_silent_cubic_falls_through_with_the_reason(self):
        pr = CubicPullRequest(answers=False)
        outcome = cubic(pr, wait=120)()
        assert outcome.verdict is None
        assert "no Cubic review of" in outcome.reason
        assert (
            "may not answer a request posted by github-actions[bot]" in outcome.reason
        )
        assert len(pr.comments) == 1  # asked once, not on every poll

    def test_an_earlier_request_is_not_repeated(self):
        pr = CubicPullRequest(answers=False)
        cubic(pr, wait=60)()
        cubic(pr, wait=60)()
        assert len(pr.comments) == 1

    def test_a_pasted_marker_does_not_suppress_the_request(self):
        pr = CubicPullRequest(answers=False)
        marker = CubicSource.MARKER.format(head=HEAD)
        pr.comments.append({"user": {"login": "someone"}, "body": f"hi {marker}"})
        cubic(pr, wait=60)()
        assert [c["user"]["login"] for c in pr.comments] == [
            "someone",
            "github-actions[bot]",
        ]

    def test_a_silent_cubic_still_blocks_on_an_open_blocker(self):
        pr = CubicPullRequest(threads=[cubic_thread("P0: The token is logged.")])
        outcome = cubic(pr, wait=60)()
        assert outcome.verdict == BLOCKING and len(outcome.findings) == 1

    def test_the_chain_moves_on_when_cubic_is_silent(self):
        pr = CubicPullRequest(answers=False)
        reviewers = {"cubic": cubic(pr, wait=60), **ReviewChain.builtin()}
        result = ReviewChain("cubic,off").run(reviewers)
        assert result.source == "off"


class TestItsFindings:
    def blocker(self, **options) -> CubicPullRequest:
        review = {**RECORDED["review"]}
        thread = cubic_thread("P1: The retry drops the row.", **options)
        return CubicPullRequest(
            reviews=[review], threads=[thread], texts={"app/users.py": "x\n" * 30}
        )

    def test_a_confirmed_blocker_blocks_and_the_confirmation_is_posted(self):
        pr = self.blocker()
        outcome = cubic(pr, FakeJudge("groq", REAL))()
        assert outcome.verdict == BLOCKING
        (finding,) = outcome.findings
        assert finding.severity == "Major" and finding.reviewer == "`cubic`"
        assert "**the finding is confirmed**" in pr.replies[0][1]

    def test_an_unconfirmed_blocker_goes_to_tech_debt(self):
        pr = self.blocker()
        outcome = cubic(pr, FakeJudge("groq", FALSE))()
        assert outcome.verdict == APPROVE
        assert "1 not confirmed by a second provider" in outcome.reason
        assert "**the finding is not confirmed**" in pr.replies[0][1]
        assert "kind=confirm" in pr.replies[0][1]

    def test_a_rerun_reuses_the_confirmation(self):
        pr = self.blocker()
        cubic(pr, FakeJudge("groq", FALSE))()
        posted = pr.replies[0][1]
        pr.threads[0]["comments"]["nodes"].append(
            {"author": {"login": "github-actions"}, "body": posted, "databaseId": 9}
        )
        judge = FakeJudge("groq")
        assert cubic(pr, judge)().verdict == APPROVE
        assert judge.asked == [] and len(pr.replies) == 1

    def test_no_second_provider_keeps_it_blocking(self):
        pr = self.blocker()
        assert cubic(pr)().verdict == BLOCKING

    def test_a_claim_the_head_disproves_is_unverifiable(self):
        review = {**RECORDED["review"]}
        thread = cubic_thread("P1: `load_rows` is undefined, so this crashes.")
        pr = CubicPullRequest(
            reviews=[review],
            threads=[thread],
            texts={"app/users.py": "def load_rows():"},
        )
        outcome = cubic(pr, FakeJudge("groq", REAL))()
        assert outcome.verdict == APPROVE and "1 unverifiable" in outcome.reason

    def test_a_quote_cubic_attached_must_be_in_the_file(self):
        thread = cubic_thread("P1: The retry drops the row.")
        thread["comments"]["nodes"][0][
            "body"
        ] += "\n<file context>\n@@ -1 +1 @@\n+    db.drop(row)\n</file context>"
        pr = CubicPullRequest(
            reviews=[{**RECORDED["review"]}],
            threads=[thread],
            texts={"app/users.py": "x\n" * 30},
        )
        outcome = cubic(pr, FakeJudge("groq", REAL))()
        assert outcome.verdict == APPROVE and "1 unverifiable" in outcome.reason

    def test_a_low_confidence_blocker_is_noted_and_never_blocks(self):
        pr = self.blocker(confidence=3)
        outcome = cubic(pr)()
        assert outcome.verdict == APPROVE
        assert "1 low-confidence (≤4) counted as Minor" in outcome.reason

    def test_summary_violations_with_a_thread_are_not_counted_twice(self):
        pr = CubicPullRequest(reviews=[RECORDED["review"]], threads=recorded_threads())
        source = cubic(pr)
        findings = source.parse(source.fetch())
        paths = [f.path for f in findings]
        assert paths.count("tests/test_build_wheels.py") == 1
        assert "src/omnia_infer/core/deps/render.py" in paths  # summary only

    def test_the_precision_footer_counts_cubic(self):
        pr = self.blocker()
        outcome = cubic(pr, FakeJudge("groq", FALSE))()
        assert outcome.precision == "cubic: 1 unconfirmed"


def review_listing(*violations: tuple[str, int, str]) -> dict:
    """A Cubic review of the head whose summary lists ``(path, line, text)``."""
    entries = "\n".join(
        f'<violation number="1" location="{path}:{line}">\n{text}</violation>'
        for path, line, text in violations
    )
    body = (
        "<!-- cubic:review-summary:start -->\n**1 issue found** across 1 file\n"
        f"<!-- cubic:review-summary:end -->\n{entries}"
    )
    return {"user": {"login": "cubic-dev-ai[bot]"}, "commit_id": HEAD, "body": body}


class TestSummaryEntries:
    def test_a_different_finding_near_a_thread_is_kept(self):
        thread = cubic_thread("P2: Rename this helper.", line=5)
        review = review_listing(
            ("app/users.py", 6, "P1: The token is logged."),
            ("app/users.py", 5, "P2: Rename this helper."),
        )
        pr = CubicPullRequest(
            reviews=[review], threads=[thread], texts={"app/users.py": "x\n" * 30}
        )
        source = cubic(pr)
        texts = [f.body for f in source.parse(source.fetch())]
        assert texts == ["Rename this helper.", "The token is logged."]
        assert source().verdict == BLOCKING

    def test_a_summary_blockers_confirmation_is_posted_and_reused(self):
        review = review_listing(("app/users.py", 6, "P1: The token is logged."))
        pr = CubicPullRequest(reviews=[review], texts={"app/users.py": "x\n" * 30})
        assert cubic(pr, FakeJudge("groq", FALSE))().verdict == APPROVE
        (posted,) = pr.comments
        assert "`app/users.py:6`" in posted["body"]
        assert "kind=confirm" in posted["body"]
        judge = FakeJudge("groq", REAL)  # would block, if it were asked again
        outcome = cubic(pr, judge)()
        assert outcome.verdict == APPROVE
        assert judge.asked == [] and len(pr.comments) == 1

    def test_a_summary_blockers_confirmation_is_asked_again_when_its_code_changes(
        self,
    ):
        review = review_listing(("app/users.py", 6, "P1: The token is logged."))
        pr = CubicPullRequest(reviews=[review], texts={"app/users.py": "x\n" * 30})
        cubic(pr, FakeJudge("groq", FALSE))()
        pr.texts["app/users.py"] = "y\n" * 30
        judge = FakeJudge("groq", REAL)
        assert cubic(pr, judge)().verdict == BLOCKING
        assert len(judge.asked) == 1 and len(pr.comments) == 2

    def test_a_summary_blocker_still_blocks_when_cubic_misses_a_later_head(self):
        older = {
            **review_listing(("app/users.py", 6, "P0: The token is logged.")),
            "commit_id": "0" * 40,
        }
        pr = CubicPullRequest(
            reviews=[older], answers=False, texts={"app/users.py": "x\n" * 30}
        )
        outcome = cubic(pr, wait=60)()
        assert outcome.verdict == BLOCKING
        assert (
            outcome.findings[0].status == "listed in its review summary, with no thread"
        )

    def test_an_unreadable_review_list_keeps_a_silent_cubic_blocking(self):
        from review_gate.pull_request import ApiError

        pr = CubicPullRequest(answers=False)
        source = cubic(pr, wait=60)
        calls = {"n": 0}

        def reviews():
            calls["n"] += 1
            if calls["n"] > 2:
                raise ApiError("HTTP 502")
            return []

        pr.reviews = reviews
        outcome = source()
        assert outcome.verdict == BLOCKING and "could not be checked" in outcome.reason

    def test_a_fallback_summary_claim_the_head_disproves_does_not_block(self):
        older = {
            **review_listing(
                ("app/users.py", 6, "P0: `load_rows` is undefined, so this crashes.")
            ),
            "commit_id": "0" * 40,
        }
        pr = CubicPullRequest(
            reviews=[older], answers=False, texts={"app/users.py": "def load_rows():"}
        )
        assert cubic(pr, wait=60)().verdict is None

    def test_a_summary_blocker_on_a_deleted_file_is_cleared_by_change(self):
        older = {
            **review_listing(("app/gone.py", 6, "P0: The token is logged.")),
            "commit_id": "0" * 40,
        }
        pr = CubicPullRequest(reviews=[older], answers=False)
        assert cubic(pr, wait=60)().verdict is None

    def test_a_summary_blocker_on_an_unreadable_file_keeps_blocking(self):
        from review_gate.pull_request import ApiError

        older = {
            **review_listing(("app/users.py", 6, "P0: The token is logged.")),
            "commit_id": "0" * 40,
        }
        pr = CubicPullRequest(reviews=[older], answers=False)

        def broken(path, ref):
            raise ApiError("HTTP 502")

        pr.file_text = broken
        assert cubic(pr, wait=60)().verdict == BLOCKING

    def test_a_summary_blocker_whose_line_changed_since_is_cleared(self):
        older = {
            **review_listing(("app/users.py", 6, "P0: The token is logged.")),
            "commit_id": "0" * 40,
        }
        pr = CubicPullRequest(
            reviews=[older], answers=False, texts={"app/users.py": "x\n" * 30}
        )
        pr.compares["0" * 40] = [
            {
                "filename": "app/users.py",
                "status": "modified",
                "patch": "@@ -5,3 +5,3 @@\n a\n-log(token)\n+log(user)\n b\n",
            }
        ]
        assert cubic(pr, wait=60)().verdict is None

    def test_after_a_force_push_the_lines_text_decides(self):
        older = {
            **review_listing(("app/users.py", 2, "P0: The token is logged.")),
            "commit_id": "0" * 40,
        }
        pr = CubicPullRequest(
            reviews=[older], answers=False, texts={"app/users.py": "a\nsafe()\nb"}
        )
        head_text = pr.texts["app/users.py"]
        pr.file_text = lambda path, ref: (
            "a\nlog(token)\nb" if ref == "0" * 40 else head_text
        )
        assert cubic(pr, wait=60)().verdict is None
        pr.file_text = lambda path, ref: "a\nlog(token)\nb"
        assert cubic(pr, wait=60)().verdict == BLOCKING


class TestClearedByChange:
    def test_an_inline_finding_on_a_deleted_file_does_not_block(self):
        thread = cubic_thread("P1: The token is logged.", path="app/gone.py")
        pr = CubicPullRequest(
            reviews=[review_listing()], threads=[thread], texts={"app/users.py": "x\n"}
        )
        assert cubic(pr)().verdict == APPROVE

    def test_an_outdated_open_thread_does_not_block(self):
        thread = {**cubic_thread("P1: The token is logged."), "isOutdated": True}
        pr = CubicPullRequest(
            reviews=[review_listing()],
            threads=[thread],
            texts={"app/users.py": "x\n" * 30},
        )
        judge = FakeJudge("groq", REAL)  # it would confirm: the change clears it first
        assert cubic(pr, judge)().verdict == APPROVE

    def test_a_resolved_threads_summary_copy_is_left_to_the_audit(self):
        thread = cubic_thread("P1: The token is logged.", resolved=True)
        pr = CubicPullRequest(
            reviews=[review_listing(("app/users.py", 5, "P1: The token is logged."))],
            threads=[thread],
            texts={"app/users.py": "x\n" * 30},
        )
        source = cubic(pr)
        assert source.parse(source.fetch()) == []
