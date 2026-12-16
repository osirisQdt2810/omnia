"""Tests for checking a finding against the code it is about (:class:`FindingVerifier`)."""

from __future__ import annotations

from review_gate.findings.files import HeadFiles
from review_gate.findings.finding import RawFinding
from review_gate.findings.verifier import FindingVerifier

from tests.scripts.ci.review_gate.fakes import (
    HEAD,
    PATH,
    FakePullRequest,
    head_line,
)


def check(paths=(PATH,), texts=None) -> FindingVerifier:
    pr = FakePullRequest(texts=texts)
    return FindingVerifier(HeadFiles(pr, HEAD), paths)


def found(line=5, quote=None, title="SQL injection", body="Why.") -> RawFinding:
    return RawFinding(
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
        assert why == (
            "it calls `PullRequestApi.issue_comments` missing, but app/api.py has it"
        )

    def test_a_method_of_another_class_does_not_answer_the_claim(self):
        claim = found(body="`Foo.bar` does not exist, so this fails.")
        other = "class Other:\n    def bar(self): ..."
        assert check((PATH, "app/api.py"), {"app/api.py": other}).reason(claim) == ""

    def test_a_denial_claims_nothing(self):
        assert FindingVerifier.claimed_missing("`foo` is not missing here") == []

    def test_a_use_of_the_symbol_is_not_its_definition(self):
        claim = found(body="`missing_func` is undefined, so this call fails.")
        caller = "result = missing_func(1)\nmissing_func(2)"
        assert check((PATH, "app/use.py"), {"app/use.py": caller}).reason(claim) == ""

    def test_definitions_of_every_kind_count(self):
        for text in (
            "def load(x):",
            "class load:",
            "async def load():",
            "load = make()",
            "    self.load: int = 3",
            "from app.io import read, load",
            "import numpy as load",
            "const load = () => 1",
        ):
            assert FindingVerifier.definition("load").search(text), text
        assert not FindingVerifier.definition("load").search("x = load(1)")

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

    def test_a_test_of_other_code_does_not_answer_no_tests(self):
        claim = found(body="There are no tests for this new behaviour.")
        assert check((PATH, "tests/app/test_billing.py")).reason(claim) == ""

    def test_no_tests_when_the_pr_changes_none_keeps_the_finding(self):
        claim = found(body="There are no tests for this new behaviour.")
        assert check().reason(claim) == ""

    def test_the_claims_are_read_from_common_phrasings(self):
        text = "Missing `run_tests` helper; `Foo.bar` is not defined; no such `baz`."
        assert FindingVerifier.claimed_missing(text) == ["run_tests", "Foo.bar", "baz"]


class TestTheWindow:
    def test_a_finding_with_no_line_has_no_window(self):
        files = HeadFiles(FakePullRequest(texts={PATH: "a\nb\nc\n"}), HEAD)
        assert files.window(PATH, 0, 15) == []
        assert files.window(PATH, 2, 0) == [(2, "b")]
