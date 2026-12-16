"""The open Tech debt items in the files a PR changes (:class:`TouchedDebt`).

A new task's PR should fix the open items in the files it touches. On each PR-pipeline event
(opened, synchronize, …) the action (``--mode touched``) lists them in ONE sticky PR comment, found by
:attr:`TouchedDebt.MARKER`, with ready-to-paste ``Fixes td:<id>`` lines; when none apply the
comment goes. ``python -m scripts.dev.tech_debt_touched`` prints the same list for a local
branch before it is pushed.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from collections.abc import Iterable

from tech_debt.issue import DebtLedger


class TouchedDebt:
    """The repo's Tech debt items (its issue's comments), read for the open items in some
    changed files."""

    MARKER = "<!-- tech-debt-touched -->"

    def __init__(self, ledger: DebtLedger, issue_number: int | None = None) -> None:
        self._ledger = ledger
        self._issue = issue_number

    def items(self, changed: Iterable[str]) -> list[tuple[str, str]]:
        """Return ``(id, text)`` of each open item whose file is among ``changed``.

        An HTML comment opener in an item's text is broken: the text may be a person's, and
        reposted by the bot it must never carry (or forge) a hidden marker, such as the
        Review gate's report marker.
        """
        files = set(changed)
        return [
            (item_id, text.replace("<!--", "<! --"))
            for item_id, path, text in self._ledger.open_lines()
            if path in files
        ]

    def text(self, changed: Iterable[str]) -> str:
        """Return the items as plain lines for a terminal; empty when none apply."""
        items = self.items(changed)
        if not items:
            return ""
        lines = [
            f"{len(items)} open Tech debt item(s) in the files this branch changes:"
        ]
        lines += [f"- {text}" for _, text in items]
        lines += ["", "Paste into the PR body for the ones you fix:", ""]
        lines += [f"Fixes td:{item_id}" for item_id, _ in items]
        return "\n".join(lines) + "\n"

    def comment(self, changed: Iterable[str]) -> str | None:
        """Return the sticky comment's body, or ``None`` when no open item applies."""
        items = self.items(changed)
        if not items:
            return None
        issue = f" (issue #{self._issue})" if self._issue else ""
        lines = [
            self.MARKER,
            "## Tech debt in the files this PR changes",
            "",
            f"This PR changes files with {len(items)} open Tech debt item(s){issue}. Fix"
            " them here when you can, and paste the lines of those you fixed into the PR"
            " body: the merge ticks them.",
            "",
        ]
        lines += [f"- {text}" for _, text in items]
        lines += ["", "```", *[f"Fixes td:{item_id}" for item_id, _ in items], "```"]
        return "\n".join(lines) + "\n"
