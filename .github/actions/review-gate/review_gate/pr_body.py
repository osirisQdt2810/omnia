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
        fence = ""  # the opening fence run, e.g. "````"; empty outside a code block
        comment = False  # inside a multi-line <!-- ... --> (GitHub renders none of it)
        for raw in self._text.replace("\r", "").splitlines():
            line = raw.rstrip()
            stripped = line.lstrip()
            indent = len(line) - len(line.lstrip(" "))
            # Four or more spaces is an indented code block: never a fence or a heading.
            run = self._fence_run(stripped) if indent <= 3 else ""
            if fence:
                # Only the same character, at least as long, closes the block.
                if (
                    run
                    and run[0] == fence[0]
                    and len(run) >= len(fence)
                    and run == stripped
                ):
                    fence = ""
                continue
            if comment:
                comment = "-->" not in line
                continue
            if run:
                fence = run
                continue
            if stripped.startswith("<!--") and "-->" not in stripped:
                comment = True
                continue
            if indent <= 3 and stripped.startswith("#"):
                found.add(stripped)
        return found

    @classmethod
    def _fence_run(cls, line: str) -> str:
        """Return the line's leading fence run (three or more ` or ~), or empty."""
        for char in ("`", "~"):
            if line.startswith(char * 3):
                return line[: len(line) - len(line.lstrip(char))]
        return ""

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
