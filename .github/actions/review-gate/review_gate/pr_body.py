"""Whether a PR description keeps its template's sections (:class:`PullRequestBody`).

``python -m review_gate.pr_body`` reads ``BODY`` (the description) and ``HEADINGS`` (the
required heading lines, one per line) and exits 1, listing what is missing, when a heading is
absent. A heading counts only as a real Markdown line outside fenced code blocks: a heading
quoted in a ``` example is not a section. Line endings and trailing spaces do not matter.

Pure, apart from the entry point: stdlib only.
"""

from __future__ import annotations

import os
import sys


class PullRequestBody:
    """A PR description, read as its heading lines outside code fences."""

    FENCES = ("```", "~~~")

    def __init__(self, text: str) -> None:
        self._text = text

    def headings(self) -> set[str]:
        """Return every ``#`` line outside fenced code, normalised."""
        found: set[str] = set()
        fence = ""
        for raw in self._text.replace("\r", "").splitlines():
            line = raw.rstrip()
            marker = line.lstrip()[:3]
            if marker in self.FENCES:
                fence = "" if fence == marker else (fence or marker)
                continue
            if not fence and line.startswith("#"):
                found.add(line)
        return found

    def missing(self, required: list[str]) -> list[str]:
        """Return the required headings the description lacks, in order."""
        present = self.headings()
        return [h for h in (r.strip() for r in required) if h and h not in present]


def main() -> int:
    """Check ``BODY`` against ``HEADINGS``; print what is missing."""
    required = os.environ.get("HEADINGS", "").splitlines()
    missing = PullRequestBody(os.environ.get("BODY", "")).missing(required)
    if not missing:
        print("All required sections present.")
        return 0
    print("PR description is missing required section(s):")
    for heading in missing:
        print(f"  {heading}")
    print("\nStart from .github/pull_request_template.md and keep every heading.")
    print('A section that does not apply gets "N/A — <reason>", not a deletion.')
    print("Headings inside ``` code blocks do not count.")
    print(
        "\nAfter fixing the description, re-run this by toggling the automerge label."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
