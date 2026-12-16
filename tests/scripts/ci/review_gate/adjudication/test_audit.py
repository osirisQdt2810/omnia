"""Tests for the rule on resolved Critical/Major model findings (:class:`ResolutionAudit`)."""

from __future__ import annotations

from review_gate.adjudication.adjudicator import Adjudicator
from review_gate.adjudication.audit import ResolutionAudit
from review_gate.adjudication.verdict import Adjudication
from review_gate.publish.thread import LlmThread
from review_gate.sources.models.chat import ProviderError

from tests.scripts.ci.review_gate.adjudication.test_adjudicator import FakeJudge
from tests.scripts.ci.review_gate.fakes import (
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


STANDS = (
    "resolved without a fix; still blocking: finding stands (adjudicator groq):"
    " The f-string still builds the SQL."
)


class TestResolvedWithoutAFix:
    def test_a_not_a_defect_verdict_clears_it_and_is_posted(self):
        judge = FakeJudge("groq", INVALID)
        pr = FakePullRequest(compares={OLD: ELSEWHERE}, texts={PATH: "x\n" * 30})
        assert audit(pr, judge).kept([resolved()]) == ()
        user = judge.asked[0][1]["content"]
        assert "validated upstream" in user and "    5 x" in user
        (thread_id, body), *_ = pr.replies
        assert thread_id == "PRRT_5"
        assert "**the finding is not a real defect** — the author's reply holds" in body
        assert "Reason: The name is validated upstream." in body
        assert "invalid**" not in body and "valid**" not in body

    def test_a_finding_that_stands_keeps_blocking_and_says_why(self):
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        (kept,) = audit(pr, FakeJudge("groq", VALID)).kept([resolved()])
        assert kept.severity == "Major"
        assert kept.status == STANDS
        assert STANDS in kept.render()
        assert "**the finding still stands** — the reply does not resolve it" in (
            pr.replies[0][1]
        )

    def test_a_force_pushed_head_is_not_a_fix(self):
        # The finding's commit no longer compares to the head: only a judge can clear it.
        pr = FakePullRequest()
        (kept,) = audit(pr, FakeJudge("groq", VALID)).kept([resolved()])
        assert kept.status == STANDS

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


def judged(pr: FakePullRequest, head: str, verdict: str = "invalid") -> LlmThread:
    """A resolved thread carrying the gate's verdict for its code and replies as they are."""
    key = ResolutionAudit(pr, head, Adjudicator([])).key(resolved())
    posted = Adjudication("groq", verdict, "Validated.", OLD, key).reply()
    return resolved(replies=(REPLY, ("github-actions", posted)))


class TestTheCache:
    def test_a_verdict_is_reused_on_a_later_head_while_the_code_is_unchanged(self):
        code = {PATH: "x\n" * 30}
        pr = FakePullRequest(compares={OLD: ELSEWHERE}, texts=code)
        thread = judged(pr, OLD)  # judged on an older head
        judge = FakeJudge("groq")
        assert audit(pr, judge).kept([thread]) == ()
        assert judge.asked == [] and pr.replies == [] and pr.edits == []

    def test_changed_code_around_the_finding_is_judged_again_by_editing_the_reply(self):
        pr = FakePullRequest(compares={OLD: ELSEWHERE}, texts={PATH: "x\n" * 30})
        thread = judged(pr, OLD)
        pr.texts[PATH] = (
            "y\n" * 30
        )  # the code there changed (outside the flagged lines)
        judge = FakeJudge("groq", VALID)
        (kept,) = audit(pr, judge).kept([thread])
        assert kept.status == STANDS and len(judge.asked) == 1
        assert pr.replies == []  # no second comment
        (comment_id, body), *_ = pr.edits
        # The thread's second reply (the verdict): line 5's ids start at 5000.
        assert comment_id == 5001 and "the finding still stands" in body

    def test_a_new_reply_is_judged_again(self):
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        key = ResolutionAudit(pr, HEAD, Adjudicator([])).key(resolved())
        posted = Adjudication("groq", "invalid", "Fine.", HEAD, key).reply()
        thread = resolved(
            replies=(REPLY, ("github-actions", posted), ("maintainer", "One more."))
        )
        judge = FakeJudge("groq", VALID)
        assert len(audit(pr, judge).kept([thread])) == 1 and len(judge.asked) == 1

    def test_code_that_only_moved_keeps_its_verdict(self):
        pr = FakePullRequest(compares={OLD: ELSEWHERE}, texts={PATH: "x\n" * 30})
        thread = judged(pr, OLD)
        pr.texts[PATH] = "\n".join(["x"] * 30 + ["tail"] * 30)  # lines added far below
        assert ResolutionAudit(pr, HEAD, Adjudicator([])).cached(thread) is not None

    def test_one_run_decides_each_thread_once(self):
        judge = FakeJudge("groq", VALID)
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        run = audit(pr, judge)
        assert run.kept([resolved()]) == run.kept([resolved()])
        assert len(judge.asked) == 1 and len(pr.replies) == 1

    def test_the_gates_own_reply_is_not_sent_as_the_authors_argument(self):
        posted = Adjudication("groq", "valid", "Real.", OLD, "0" * 16).reply()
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
        assert kept.status == STANDS
        assert pr.replies == []
        assert "no thread id" in capsys.readouterr().out


class TestKinds:
    def test_a_confirmation_never_stands_in_for_an_adjudication(self):
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        key = ResolutionAudit(pr, HEAD, Adjudicator([])).key(resolved())
        confirmed_away = Adjudication("groq", "invalid", "No.", HEAD, key, True).reply()
        thread = resolved(replies=(REPLY, ("github-actions", confirmed_away)))
        judge = FakeJudge("gemini", VALID)
        (kept,) = audit(pr, judge).kept([thread])
        assert len(judge.asked) == 1 and "still blocking" in kept.status

    def test_each_kind_edits_only_its_own_reply(self):
        pr = FakePullRequest(compares={OLD: ELSEWHERE})
        confirmation = Adjudication("groq", "valid", "Real.", OLD, "ab", True).reply()
        thread = resolved(replies=(REPLY, ("github-actions", confirmation)))
        audit(pr, FakeJudge("gemini", VALID)).kept([thread])
        assert pr.edits == [] and len(pr.replies) == 1


class TestChangedCode:
    def outdated(self, resolved: bool = True) -> LlmThread:
        node = thread_node(
            finding_comment("openrouter", "Major"), resolved=resolved, commit=OLD
        )
        node["line"], node["originalLine"], node["isOutdated"] = None, 2, True
        return LlmThread(node)

    def test_an_outdated_thread_is_cleared_by_change_without_asking(self):
        # The finding's commit is gone from a force-pushed history: no compare needed.
        pr = FakePullRequest()
        judge = FakeJudge("groq")
        assert audit(pr, judge).kept([self.outdated()]) == ()
        assert judge.asked == [] and pr.replies == []

    def test_an_open_outdated_thread_no_longer_blocks(self):
        pr = FakePullRequest()
        assert audit(pr, FakeJudge("groq")).cleared(self.outdated(resolved=False))

    def test_a_deleted_file_clears_the_finding(self):
        pr = FakePullRequest()
        pr.texts.pop(PATH)
        pr.file_text = lambda path, ref: pr.texts.get(path)
        judge = FakeJudge("groq")
        assert audit(pr, judge).kept([resolved()]) == ()
        assert audit(pr, judge).cleared(LlmThread(thread_node(finding_comment())))
        assert judge.asked == []

    def test_an_unreadable_file_is_not_a_deleted_one(self):
        from review_gate.pull_request import ApiError

        pr = FakePullRequest()

        def broken(path, ref):
            raise ApiError("HTTP 502")

        pr.file_text = broken
        judge = FakeJudge("groq", INVALID)
        (kept,) = audit(pr, judge).kept([resolved()])
        assert "no adjudicator available" in kept.status and judge.asked == []

    def test_a_reply_past_the_judges_limit_still_changes_the_key(self):
        long = ("maintainer", "x" * ResolutionAudit.REPLIES_LIMIT)
        first = resolved(replies=(long,))
        later = resolved(replies=(long, ("maintainer", "One more argument.")))
        pr = FakePullRequest()
        keys = ResolutionAudit(pr, HEAD, Adjudicator([]))
        assert keys.key(first) != ResolutionAudit(pr, HEAD, Adjudicator([])).key(later)

    def test_the_judge_reads_the_newest_reply_past_its_limit(self):
        long = ("maintainer", "x" * ResolutionAudit.REPLIES_LIMIT)
        later = resolved(replies=(long, ("maintainer", "One more argument.")))
        audit_ = ResolutionAudit(FakePullRequest(), HEAD, Adjudicator([]))
        replies = audit_.dispute(later).replies
        assert replies.endswith("One more argument.")
        assert len(replies) == ResolutionAudit.REPLIES_LIMIT
