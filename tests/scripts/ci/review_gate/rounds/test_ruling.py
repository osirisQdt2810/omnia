"""Tests for adjudicating the threads a comment asks about (:class:`ThreadRuling`)."""

from __future__ import annotations

from review_gate.adjudication.adjudicator import Adjudicator
from review_gate.adjudication.audit import ResolutionAudit
from review_gate.adjudication.verdict import Adjudication
from review_gate.publish.thread import LlmThread
from review_gate.rounds.ruling import ThreadRuling

from tests.scripts.ci.review_gate.adjudication.test_adjudicator import FakeJudge
from tests.scripts.ci.review_gate.fakes import (
    HEAD,
    OLD,
    PATH,
    FakePullRequest,
    finding_comment,
    thread_node,
)

INVALID = '{"verdict": "invalid", "reason": "The name is validated upstream."}'
VALID = '{"verdict": "valid", "reason": "The f-string still builds the SQL."}'
UNRELATED = [
    {
        "filename": PATH,
        "status": "modified",
        "patch": "@@ -40,3 +40,3 @@\n a\n-b\n+c\n d\n",
    }
]


class RulingPullRequest(FakePullRequest):
    def __init__(self, **options) -> None:
        super().__init__(compares={OLD: UNRELATED}, **options)
        self.states: list[tuple[str, bool]] = []

    def set_resolved(self, thread_id, resolved):
        self.states.append((thread_id, resolved))


def thread(resolved=False, answers=(), source="openrouter") -> LlmThread:
    node = thread_node(finding_comment(source, "Major"), resolved=resolved, commit=OLD)
    for login, association, body in answers:
        node["comments"]["nodes"].append(
            {"author": {"login": login}, "authorAssociation": association, "body": body}
        )
    return LlmThread(node)


def ruling(pr: RulingPullRequest, *judges: FakeJudge) -> ThreadRuling:
    return ThreadRuling(pr, ResolutionAudit(pr, HEAD, Adjudicator(judges)))


REPLY = ("maintainer", "OWNER", "False positive: validated upstream.")


class TestPending:
    def test_a_trusted_reply_after_no_verdict_is_pending(self):
        pr = RulingPullRequest()
        replied, silent = thread(answers=[REPLY]), thread()
        assert ruling(pr).pending([replied, silent]) == [replied]

    @staticmethod
    def verdict(pr: RulingPullRequest, head: str, word: str = "valid") -> str:
        key = ResolutionAudit(pr, HEAD, Adjudicator([])).key(thread(answers=[REPLY]))
        return Adjudication("groq", word, "Real.", head, key).reply()

    def test_a_verdict_for_the_reply_and_code_is_not_asked_again(self):
        pr = RulingPullRequest()
        verdict = self.verdict(pr, HEAD)
        judged = thread(answers=[REPLY, ("github-actions", "NONE", verdict)])
        assert ruling(pr).pending([judged]) == []

    def test_a_new_push_alone_does_not_ask_again(self):
        pr = RulingPullRequest()
        verdict = self.verdict(pr, OLD, "invalid")
        judged = thread(answers=[REPLY, ("github-actions", "NONE", verdict)])
        assert ruling(pr).pending([judged]) == []

    def test_a_new_reply_after_the_verdict_is_pending_again(self):
        pr = RulingPullRequest()
        verdict = self.verdict(pr, HEAD)
        later = ("maintainer", "OWNER", "And the caller checks it too.")
        again = thread(answers=[REPLY, ("github-actions", "NONE", verdict), later])
        assert ruling(pr).pending([again]) == [again]

    def test_untrusted_replies_and_other_reviewers_threads_are_not_pending(self):
        stranger = thread(answers=[("someone", "NONE", "False positive.")])
        coderabbit = LlmThread(thread_node("**Bug**", login="coderabbitai"))
        assert ruling(RulingPullRequest()).pending([stranger, coderabbit]) == []


class TestVerdicts:
    def test_invalid_resolves_the_thread_and_replies_with_the_reason(self):
        pr = RulingPullRequest()
        lines = ruling(pr, FakeJudge("groq", INVALID)).apply([thread(answers=[REPLY])])
        assert pr.states == [("PRRT_5", True)]
        assert "**the finding is not a real defect**" in pr.replies[0][1]
        assert "The name is validated upstream." in pr.replies[0][1]
        assert lines[0].endswith("cleared: not a defect (groq)")

    def test_valid_reopens_a_resolved_thread_and_says_why(self):
        pr = RulingPullRequest()
        target = thread(resolved=True, answers=[REPLY])
        ruling(pr, FakeJudge("groq", VALID)).apply([target])
        assert pr.states == [("PRRT_5", False)]
        assert "still stands" in pr.replies[0][1]

    def test_valid_leaves_an_open_thread_open(self):
        pr = RulingPullRequest()
        ruling(pr, FakeJudge("groq", VALID)).apply([thread(answers=[REPLY])])
        assert pr.states == [] and len(pr.replies) == 1

    def test_the_raiser_never_judges(self):
        raiser = FakeJudge("openrouter")
        pr = RulingPullRequest()
        ruling(pr, raiser, FakeJudge("gemini", INVALID)).apply([thread()])
        assert raiser.asked == []

    def test_no_adjudicator_leaves_the_thread_as_it_is(self):
        pr = RulingPullRequest()
        assert ruling(pr, FakeJudge("openrouter")).apply([thread()]) == []
        assert pr.states == [] and pr.replies == []


class TestAdjudicateCommand:
    def test_every_resolved_unfixed_blocker_is_judged_again_despite_the_cache(self):
        verdict = Adjudication("groq", "invalid", "Fine.", HEAD).reply()
        cached = thread(resolved=True, answers=[("github-actions", "NONE", verdict)])
        pr = RulingPullRequest()
        run = ruling(pr, FakeJudge("groq", VALID))
        targets = run.unfixed([cached, thread()])
        assert targets == [cached]
        run.apply(targets)
        assert pr.states == [("PRRT_5", False)]


class TestChangedCode:
    def test_a_thread_whose_code_changed_is_resolved_without_a_model(self):
        pr = RulingPullRequest()
        node = thread_node(finding_comment("openrouter", "Major"), commit=OLD)
        node["isOutdated"] = True
        judge = FakeJudge("groq")
        (line,) = ruling(pr, judge).apply([LlmThread(node)])
        assert pr.states == [("PRRT_5", True)] and judge.asked == []
        assert line.endswith("cleared by change (the flagged code changed since)")
