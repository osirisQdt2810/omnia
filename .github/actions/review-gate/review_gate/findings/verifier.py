"""A finding checked against the code it is about (:class:`FindingVerifier`).

Findings raised before (an open thread's, or twice in one review) are dropped first
(:meth:`FindingVerifier.fresh`). Then two mechanical checks, each dropping the finding as
unverifiable (with the reason):

1. **Quote:** the finding's ``quote`` must appear in its file at the head within
   :attr:`FindingVerifier.NEAR` lines of its line, whitespace ignored. A finding with no quote,
   or whose quote is nowhere near, is a guess (or a hallucination) and is dropped.
2. **Missing claims:** a finding that says a backticked symbol is missing, undefined or does
   not exist is dropped when its file or any file of the PR *defines* the symbol (a use, like
   the one the finding quotes, proves nothing; ``Foo.bar`` needs ``bar`` defined in a file that
   defines ``Foo``; "is not missing" claims nothing); one that says there are no tests is
   dropped when the PR changes a test file named for the finding's file.

Pure apart from reading the head's files (:class:`HeadFiles`).
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from review_gate.findings.files import HeadFiles
from review_gate.findings.finding import RawFinding


class FindingVerifier:
    """Checks findings against the head's files."""

    #: Lines either side of the finding's line the quote may sit on.
    NEAR = 15
    #: "`X` is missing / undefined / not defined / does not exist / not found", and
    #: "missing `X`" / "no `X`".
    MISSING = re.compile(
        r"`(?P<a>[\w.]+)`[^.`\n]{0,40}?\b(?:is|are)?\s*(?:missing|undefined|not defined"
        r"|does not exist|doesn't exist|not found|not implemented|absent)"
        r"|\b(?:missing|undefined|no such|lacks?)\s+(?:a\s+|the\s+)?"
        r"(?:\w+\s+){0,2}`(?P<b>[\w.]+)`",
        re.IGNORECASE,
    )
    #: A MISSING match that denies it: "`X` is not missing", "isn't undefined".
    DENIED = re.compile(r"(?:\bnot|n't|\bnever)\s+(?:missing|undefined|absent)\b", re.I)
    NO_TESTS = re.compile(
        r"\b(?:no|missing|without|lacks?)\s+(?:\w+\s+){0,2}tests?\b"
        r"|\btests?\s+(?:are|is)\s+missing\b",
        re.IGNORECASE,
    )

    def __init__(
        self, files: HeadFiles, paths: Sequence[str], require_quote: bool = True
    ) -> None:
        self._files = files
        self._paths = list(paths)
        #: A hosted bot's finding carries no quote: only a quote it does carry is checked.
        self._require_quote = require_quote

    def reason(self, finding: RawFinding) -> str:
        """Why ``finding`` is unverifiable; empty when it holds up."""
        quote = self._squash(finding.quote)
        if not quote and self._require_quote:
            return "no quote of the code it criticises"
        if quote:
            window = self._files.window(finding.path, finding.line, self.NEAR)
            near = self._squash("\n".join(text for _, text in window))
            if quote not in near:
                return f"its quote is not in {finding.path} near line {finding.line}"
        text = f"{finding.title}\n{finding.body}"
        for symbol in self.claimed_missing(text):
            where = self._find(symbol, finding.path)
            if where:
                return f"it calls `{symbol}` missing, but {where} has it"
        if self.NO_TESTS.search(text):
            tests = [p for p in self._paths if self.tests_of(p, finding.path)]
            if tests:
                return f"it says tests are missing, but the PR changes {tests[0]}"
        return ""

    @staticmethod
    def fresh(
        findings: Sequence[RawFinding], seen: set[tuple[str, str]]
    ) -> list[RawFinding]:
        """The findings not raised before (``seen``: open threads' and earlier answers'
        ``(path, title)`` keys, which it extends)."""
        kept = []
        for finding in findings:
            if finding.key not in seen:
                seen.add(finding.key)
                kept.append(finding)
        return kept

    @classmethod
    def claimed_missing(cls, text: str) -> list[str]:
        """The backticked symbols ``text`` says are missing or undefined (``Foo.bar`` kept
        whole: its owner is checked too)."""
        found = []
        for match in cls.MISSING.finditer(text):
            symbol = match["a"] or match["b"]
            if symbol and not cls.DENIED.search(match.group(0)):
                found.append(symbol)
        return list(dict.fromkeys(found))

    @classmethod
    def tests_of(cls, test: str, path: str) -> bool:
        """Whether ``test`` is a test file named for ``path`` (``test_<stem>``,
        ``<stem>_test``, ``<stem>.test.js``)."""
        if not path or not cls.is_test(test):
            return False
        stem = path.rsplit("/", 1)[-1].split(".", 1)[0]
        return bool(stem) and stem in test.rsplit("/", 1)[-1]

    @staticmethod
    def is_test(path: str) -> bool:
        """Whether ``path`` is a test file."""
        name = path.rsplit("/", 1)[-1]
        return (
            path.startswith("tests/")
            or "/tests/" in path
            or name.startswith("test_")
            or name.endswith(("_test.py", ".test.js", ".test.ts", ".spec.ts"))
        )

    @staticmethod
    def definition(symbol: str) -> re.Pattern[str]:
        """Where ``symbol`` is defined, not merely used: a ``def``/``class``/``function``/
        ``const``/``let``/``var``, an assignment or annotation at the start of a line
        (``self.`` allowed), or an import that binds it."""
        name = re.escape(symbol)
        return re.compile(
            rf"\b(?:async\s+def|def|class|function|const|let|var)\s+{name}\b"
            rf"|^[ \t]*(?:self\.)?{name}[ \t]*(?::[^=\n]*)?=(?!=)"
            rf"|^[ \t]*import\s+(?:[\w.]+\s*,\s*)*{name}\b"
            rf"|^[ \t]*from\s+[\w.]+\s+import\s+[^\n]*\b{name}\b"
            rf"|\bimport\s+[\w.]+\s+as\s+{name}\b",
            re.MULTILINE,
        )

    def _find(self, symbol: str, first: str) -> str:
        """The file (the finding's own first, then the PR's) that defines ``symbol``; for
        ``Owner.name``, one that defines both (``self``/``cls`` own nothing to look for).
        """
        *owners, name = symbol.split(".")
        owner = owners[-1] if owners and owners[-1] not in ("self", "cls") else ""
        defined = self.definition(name)
        owned = self.definition(owner) if owner else None
        for path in dict.fromkeys([first, *self._paths]):
            text = self._files.text(path)
            if text and defined.search(text) and (owned is None or owned.search(text)):
                return path
        return ""

    @staticmethod
    def _squash(text: str) -> str:
        return "".join(text.split())
