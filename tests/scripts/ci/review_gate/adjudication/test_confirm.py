"""Tests for confirming a blocking finding with a second provider (:class:`CrossCheck`)."""

from __future__ import annotations

from review_gate.adjudication.confirm import Confirmer, CrossCheck
from review_gate.findings.files import HeadFiles
from review_gate.findings.finding import RawFinding
from review_gate.sources.models.chat import ProviderError

from tests.scripts.ci.review_gate.adjudication.test_adjudicator import FakeJudge
from tests.scripts.ci.review_gate.fakes import (
    HEAD,
    PATH,
    FakePullRequest,
    head_line,
)

REAL = '{"verdict": "valid", "reason": "The f-string builds the SQL."}'
FALSE = '{"verdict": "invalid", "reason": "Python 3.13 is released."}'


def major(severity="Major") -> RawFinding:
    return RawFinding(PATH, 5, severity, "SQL injection", "Why.", head_line(5))


def screen(*judges, findings=None, raiser="groq"):
    check = CrossCheck(Confirmer(judges), HeadFiles(FakePullRequest(), HEAD), HEAD)
    return check.screen(findings or [major()], raiser)


class TestCrossCheck:
    def test_a_confirmed_finding_keeps_its_severity(self):
        judge = FakeJudge("openrouter", REAL)
        (kept,), unconfirmed = screen(judge)
        assert kept.severity == "Major" and unconfirmed == 0
        user = judge.asked[0][1]["content"]
        assert "SQL injection" in user and "    5 " in user
        assert "Author's reply" not in user

    def test_an_unconfirmed_finding_is_posted_as_minor_with_a_note(self):
        (kept,), unconfirmed = screen(FakeJudge("openrouter", FALSE))
        assert kept.severity == "Minor" and unconfirmed == 1
        assert "raised as Major, but `openrouter` did not confirm it" in kept.body
        assert "Python 3.13 is released." in kept.body

    def test_the_raiser_never_confirms_its_own_finding(self):
        raiser = FakeJudge("groq")
        (kept,), _ = screen(raiser, FakeJudge("gemini", REAL))
        assert raiser.asked == [] and kept.severity == "Major"

    def test_no_second_provider_keeps_it_blocking(self):
        judge = FakeJudge(
            "openrouter", ProviderError("rate limited or out of quota (429)")
        )
        (kept,), unconfirmed = screen(judge)
        assert kept.severity == "Major" and unconfirmed == 0

    def test_minor_findings_are_not_cross_checked(self):
        judge = FakeJudge("openrouter")
        (kept,), _ = screen(judge, findings=[major("Minor")])
        assert judge.asked == [] and kept.severity == "Minor"


class TestUnreadableFile:
    def test_a_finding_in_an_unreadable_file_keeps_blocking(self):
        judge = FakeJudge("openrouter", FALSE)
        gone = RawFinding("gone.py", 5, "Major", "Leak", "Why.", "x")
        (kept,), unconfirmed = screen(judge, findings=[gone])
        assert kept.severity == "Major" and unconfirmed == 0 and judge.asked == []


class TestDisputeKey:
    def check(self, pr=None) -> CrossCheck:
        return CrossCheck(Confirmer([]), HeadFiles(pr or FakePullRequest(), HEAD), HEAD)

    def test_the_same_finding_on_the_same_code_has_the_same_key(self):
        first = self.check().dispute(major(), "groq")
        again = self.check().dispute(major(), "groq")
        assert first.key and first.key == again.key

    def test_other_words_make_another_key(self):
        other = RawFinding(PATH, 5, "Major", "Token logged", "Why.", head_line(5))
        assert (
            self.check().dispute(major(), "groq").key
            != self.check().dispute(other, "groq").key
        )
