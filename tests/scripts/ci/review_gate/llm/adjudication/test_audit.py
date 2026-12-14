"""Tests for the rule on resolved Critical/Major model findings (:class:`ResolutionAudit`)."""

from __future__ import annotations

from review_gate.llm.adjudication.adjudicator import Adjudicator
from review_gate.llm.adjudication.audit import ResolutionAudit
from review_gate.llm.adjudication.verdict import Adjudication
from review_gate.llm.chat import ProviderError
from review_gate.llm.thread import LlmThread

from tests.scripts.ci.review_gate.llm.adjudication.test_adjudicator import FakeJudge
from tests.scripts.ci.review_gate.llm.fakes import (
    HEAD,
    OLD,
    PATH,
    FakePullRequest,
    finding_comment,
    thread_node,
)

REPLY = ("maintainer", "Not a defect: the name is validated upstream.")
#: A later commit rewrote line 5 of PATH.
FIX = [
    {
        "filename": PATH,
        "status": "modified",
        "patch": "@@ -4,3 +4,3 @@\n a\n-bad\n+good\n b\n",
    }
]
#: A later commit changed PATH far from line 5.
ELSEWHERE = [
    {
        "filename": PATH,
        "status": "modified",
        "patch": "@@ -40,3 +40,3 @@\n a\n-bad\n+good\n b\n",
    }
]
INVALID = '{"verdict": "invalid", "reason": "The name is validated upstream."}'
VALID = '{"verdict": "valid", "reason": "The f-string still builds the SQL."}'


def resolved(source: str = "openrouter", replies=(REPLY,), **options) -> LlmThread:
    body = finding_comment(source, "Major")
    return LlmThread(
        thread_node(body, resolved=True, replies=replies, commit=OLD, **options)
    )


def audit(pr: FakePullRequest, *judges: FakeJudge) -> ResolutionAudit:
    return ResolutionAudit(pr, HEAD, Adjudicator(judges))


class TestResolvedWithAFix:
    def test_a_fix_to_the_flagged_lines_clears_it_without_asking(self):
        judge = FakeJudge("groq")
        pr = FakePullRequest(compares={OLD: FIX})
        assert audit(pr, judge).kept([resolved()]) == ()
        assert judge.asked == [] and pr.replies == []


class TestResolvedWithoutAFix:
    def test_an_invalid_verdict_clears_it_and_is_posted(self):
        judge = FakeJudge("groq", INVALID)
        pr = FakePullRequest(compares={OLD: ELSEWHERE}, texts={PATH: "x\n" * 30})
        assert audit(pr, judge).kept([resolved()]) == ()
        user = judge.asked[0][1]["content"]
        assert "validated upstream" in user and "    5 x" in user
        (thread_id, body), *_ = pr.replies
        assert thread_id == "PRRT_5" and "**invalid**" in body

    def test_a_valid_verdict_keeps_it_blocking_and_says_why(self):
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        (kept,) = audit(pr, FakeJudge("groq", VALID)).kept([resolved()])
        assert kept.severity == "Major"
        assert kept.status == (
            "resolved without a fix; adjudicator groq says valid:"
            " The f-string still builds the SQL."
        )
        assert "resolved without a fix; adjudicator groq says valid" in kept.render()
        assert "**valid**" in pr.replies[0][1]

    def test_a_force_pushed_head_is_not_a_fix(self):
        # The finding's commit no longer compares to the head: only a judge can clear it.
        pr = FakePullRequest()
        (kept,) = audit(pr, FakeJudge("groq", VALID)).kept([resolved()])
        assert "adjudicator groq says valid" in kept.status

    def test_the_raiser_is_never_the_adjudicator(self):
        raiser = FakeJudge("openrouter")
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        assert audit(pr, raiser, FakeJudge("gemini", INVALID)).kept([resolved()]) == ()
        assert raiser.asked == []


class TestNoAdjudicator:
    def test_a_spent_quota_keeps_it_blocking_with_the_reason(self):
        judge = FakeJudge("groq", ProviderError("rate limited or out of quota (429)"))
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        (kept,) = audit(pr, judge).kept([resolved()])
        assert kept.status == (
            "resolved without a fix; no adjudicator available"
            " (groq: rate limited or out of quota (429))"
        )
        assert pr.replies == []


class TestTheCache:
    def test_a_verdict_posted_for_the_head_is_reused(self):
        posted = Adjudication("groq", "invalid", "Validated.", HEAD).reply()
        judge = FakeJudge("groq")
        thread = resolved(replies=(REPLY, ("github-actions", posted)))
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        assert audit(pr, judge).kept([thread]) == ()
        assert judge.asked == [] and pr.replies == []

    def test_a_verdict_for_an_older_head_is_asked_again(self):
        posted = Adjudication("groq", "invalid", "Validated.", OLD).reply()
        judge = FakeJudge("groq", VALID)
        thread = resolved(replies=(REPLY, ("github-actions", posted)))
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        assert len(audit(pr, judge).kept([thread])) == 1
        assert len(judge.asked) == 1

    def test_one_run_decides_each_thread_once(self):
        judge = FakeJudge("groq", VALID)
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        run = audit(pr, judge)
        assert run.kept([resolved()]) == run.kept([resolved()])
        assert len(judge.asked) == 1 and len(pr.replies) == 1

    def test_the_gates_own_reply_is_not_sent_as_the_authors_argument(self):
        posted = Adjudication("groq", "valid", "Real.", OLD).reply()
        judge = FakeJudge("groq", VALID)
        thread = resolved(replies=(REPLY, ("github-actions", posted)))
        audit(FakePullRequest(compares={OLD: ELSEWHERE}), judge).kept([thread])
        assert "Review gate adjudication" not in judge.asked[0][1]["content"]


class TestScope:
    def test_open_and_minor_threads_are_not_audited(self):
        judge = FakeJudge("groq")
        minor = LlmThread(
            thread_node(finding_comment("openrouter", "Minor"), resolved=True)
        )
        open_major = LlmThread(thread_node(finding_comment("openrouter", "Major")))
        assert audit(FakePullRequest(), judge).kept([minor, open_major]) == ()
        assert judge.asked == []


class TestPosting:
    def test_a_thread_without_an_id_is_not_replied_to(self, capsys):
        node = thread_node(finding_comment("openrouter", "Major"), resolved=True)
        node["id"] = ""
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        (kept,) = audit(pr, FakeJudge("groq", VALID)).kept([LlmThread(node)])
        assert "adjudicator groq says valid" in kept.status
        assert pr.replies == []
        assert "no thread id" in capsys.readouterr().out
