"""The Tech debt issue's body (:class:`DebtIndex`): an index of the per-PR comments.

The items live in the issue's comments, one or more per merged PR (:class:`DebtComment`); the
body is rewritten on every run with the open count, a link to each comment that still has an
open item (with its open and total counts), how many comments are fully closed, and the rules:
closed history stays in its comments, so the body grows with the open work only.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from collections.abc import Sequence

from tech_debt.issue.comment import DebtComment


class DebtIndex:
    """The issue body, rendered from the comments that hold the items."""

    MARKER = "<!-- omnia-tech-debt -->"
    RULES = (
        "Non-blocking review findings left open at merge (CodeRabbit Minor, Trivial and"
        " Nitpick, the findings its review bodies list with no severity, and the Claude"
        " review's non-blocking notes), collected by the Tech debt workflow after every"
        " merged PR into one comment per PR below. The review gate blocks only Critical and"
        " Major findings; these wait here.\n"
        "\n"
        "Each PR fixes the open items in the files it touches (plus at most about 3 small"
        " others) and lists them in its body as `Fixes td:<id>`; the workflow ticks them when"
        " it merges. A box ticked by hand stays ticked. Open a cleanup PR when more than 15"
        " items are open.\n"
    )

    def __init__(self, comments: Sequence[DebtComment]) -> None:
        self._comments = comments

    def render(self) -> str:
        """Return the issue body."""
        entries = [e for c in self._comments for e in c.entries()]
        opened = sum(not e.done for e in entries)
        lines = [
            self.MARKER,
            f"**{opened} open** of {len(entries)} items.",
            "",
            self.RULES,
        ]
        parts: dict[int, int] = {}
        closed = 0
        for comment in self._comments:
            parts[comment.pr] = parts.get(comment.pr, 0) + 1
            here = comment.entries()
            if here and all(e.done for e in here):
                closed += 1
                continue
            part = f", part {parts[comment.pr]}" if parts[comment.pr] > 1 else ""
            name = f"#{comment.pr} ({comment.title}){part}"
            link = f"[{name}]({comment.url})" if comment.url else name
            lines.append(
                f"- {link}: {sum(not e.done for e in here)} open of {len(here)}"
            )
        if closed:
            lines.append(f"- {closed} comment(s) with every item closed (not listed)")
        return "\n".join(lines) + "\n"
