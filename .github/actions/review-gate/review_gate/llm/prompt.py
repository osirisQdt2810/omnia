"""What a model is told for one chunk (:class:`ReviewPrompt`), with the PR's context (:class:`ReviewContext`).

The system message fixes the output: ONE JSON object ``{"findings": [...]}``, each finding
``path``, ``line`` (a numbered line of the diff), ``severity`` (Critical, Major, Minor or
Trivial), ``title`` and ``body``. The user message carries the PR's title and description, the
repo's review rules (the caller's house rules, and ``.github/review-rules.md`` when the repo has
one), the findings already open on these files (so they are not raised again) and the chunk.
Each part is capped so a request stays small.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from review_gate.llm.diff.chunks import ReviewChunk


@dataclass(frozen=True)
class ReviewContext:
    """What every request of one PR shares."""

    title: str
    body: str = ""
    rules: str = ""

    BODY_LIMIT = 1500
    RULES_LIMIT = 3000

    def render(self) -> str:
        """The context block, each part capped."""
        parts = [f"## Pull request\nTitle: {self.title.strip()}"]
        body = self.body.strip()
        if body:
            parts.append(f"Description:\n{self._cap(body, self.BODY_LIMIT)}")
        if self.rules.strip():
            parts.append(
                f"## Review rules of this repo\n{self._cap(self.rules.strip(), self.RULES_LIMIT)}"
            )
        return "\n\n".join(parts)

    @staticmethod
    def _cap(text: str, limit: int) -> str:
        return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"

    @property
    def size(self) -> int:
        """The characters the context adds to every request."""
        return len(self.render())


class ReviewPrompt:
    """Builds the chat messages for one chunk."""

    SYSTEM = """You are a senior code reviewer. Review ONLY the diff you are given.

Report real problems: bugs, wrong logic, security issues, data loss, race conditions, broken
error handling, missing tests for new behaviour, and clear violations of the repo's review
rules. Report only what the diff itself shows: never guess about code you cannot see (a
caller, a test, another file). Do not praise, summarise or restate the change. Do not report
style a formatter fixes. If nothing is wrong, return no findings.

Severity (use exactly one of these words):
- Critical: breaks the product, loses data, or is a security hole.
- Major: a real bug or rule violation that must be fixed before merging.
- Minor: worth fixing, but safe to merge.
- Trivial: a small polish or naming nit.

Each diff line starts with its line number in the NEW file ("  42 + code" is an added line 42,
"  43   code" is an unchanged line 43; a removed "-" line has no number and cannot be commented).
A finding's "line" MUST be one of those numbers, on the line the problem is.

Answer with ONE JSON object and nothing else:
{"findings": [{"path": "<file path as given>", "line": <number>, "severity": "<Critical|Major|Minor|Trivial>", "title": "<one short sentence>", "body": "<why it is wrong and how to fix it, at most 5 sentences>"}]}"""

    KNOWN_LIMIT = 30

    def __init__(self, context: ReviewContext) -> None:
        self._context = context

    def messages(
        self, chunk: ReviewChunk, known: Sequence[str] = ()
    ) -> list[dict[str, str]]:
        """Return the ``messages`` of one chat request reviewing ``chunk``.

        ``known``: one line per finding already open on the chunk's files, not to repeat.
        """
        parts = [self._context.render()]
        if known:
            listed = "\n".join(f"- {line}" for line in known[: self.KNOWN_LIMIT])
            parts.append(f"## Already reported (do not repeat)\n{listed}")
        parts.append(f"## Diff to review\n{chunk.render()}")
        return [
            {"role": "system", "content": self.SYSTEM},
            {"role": "user", "content": "\n\n".join(parts)},
        ]

    @property
    def overhead(self) -> int:
        """The characters every request spends before its diff."""
        return len(self.SYSTEM) + self._context.size + 200
