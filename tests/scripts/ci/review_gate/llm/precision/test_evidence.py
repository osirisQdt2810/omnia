"""Tests for checking a finding against the code it is about (:class:`EvidenceCheck`)."""

from __future__ import annotations

from review_gate.llm.findings import LlmFinding
from review_gate.llm.precision.evidence import EvidenceCheck
from review_gate.llm.precision.files import HeadFiles

from tests.scripts.ci.review_gate.llm.fakes import (
    HEAD,
    PATH,
    FakePullRequest,
    head_line,
)


def check(paths=(PATH,), texts=None) -> EvidenceCheck:
    pr = FakePullRequest(texts=texts)
    return EvidenceCheck(HeadFiles(pr, HEAD), paths)


def found(line=5, quote=None, title="SQL injection", body="Why.") -> LlmFinding:
    return LlmFinding(
        PATH, line, "Major", title, body, head_line(line) if quote is None else quote
    )


class TestTheQuote:
    def test_a_quote_in_the_file_near_the_line_holds(self):
        assert check().reason(found()) == ""

    def test_whitespace_is_ignored(self):
        squashed = head_line(5).replace(" ", "")
        assert check().reason(found(quote=f"  {squashed}\n")) == ""

    def test_a_hallucinated_quote_is_unverifiable(self):
        # The "ueux‼" regex the model claimed to see on omnia#393.
        why = check().reason(found(quote='THINK = re.compile(r"ueux.*?‼‼")'))
        assert why == f"its quote is not in {PATH} near line 5"

    def test_a_quote_from_far_away_is_unverifiable(self):
        far = "\n".join(["x = 1"] * 40 + ["danger()"])
        assert check(texts={PATH: far}).reason(found(line=1, quote="danger()"))

    def test_no_quote_is_unverifiable(self):
        assert check().reason(found(quote="")) == "no quote of the code it criticises"


class TestMissingClaims:
    def test_a_symbol_called_missing_that_the_head_has_is_unverifiable(self):
        claim = found(
            body="`PullRequestApi.issue_comments` does not exist, so this fails."
        )
        other = "class PullRequestApi:\n    def issue_comments(self): ..."
        why = check((PATH, "app/api.py"), {"app/api.py": other}).reason(claim)
        assert why == "it calls `issue_comments` missing, but app/api.py has it"

    def test_a_symbol_really_missing_keeps_the_finding(self):
        claim = found(body="`frobnicate` is undefined here.")
        assert check().reason(claim) == ""

    def test_no_tests_when_the_pr_changes_a_test_file_is_unverifiable(self):
        claim = found(body="There are no tests for this new behaviour.")
        why = check((PATH, "tests/app/test_users.py")).reason(claim)
        assert (
            why
            == "it says tests are missing, but the PR changes tests/app/test_users.py"
        )

    def test_no_tests_when_the_pr_changes_none_keeps_the_finding(self):
        claim = found(body="There are no tests for this new behaviour.")
        assert check().reason(claim) == ""

    def test_the_claims_are_read_from_common_phrasings(self):
        text = "Missing `run_tests` helper; `Foo.bar` is not defined; no such `baz`."
        assert EvidenceCheck.claimed_missing(text) == ["run_tests", "bar", "baz"]
