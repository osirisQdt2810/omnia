"""What CodeRabbit still has open on a PR, counted (:class:`FindingTally`).

The gate's report says it in one line, so an APPROVE with open non-blocking findings is never
read as "everything resolved": ``0 Critical/Major open; non-blocking open: 3 Minor, 1 Trivial
(logged to Tech debt)``, or for a block ``22 Critical/Major open: 1 Major in a thread, 21 Major
findings in the review body; …``. It counts the open CodeRabbit threads and the newest review
body's findings; a body entry a thread already holds is left out by the caller
(:meth:`ReviewBody.key`), so nothing is counted twice.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field

from review_gate.sources.hosted.coderabbit.review_body import BodyFinding
from review_gate.sources.hosted.coderabbit.severity import SeverityLabel
from review_gate.sources.hosted.coderabbit.thread import ReviewThread


@dataclass(frozen=True)
class FindingTally:
    """The open findings by severity: blocking ones by where they are, and the rest."""

    #: ``{severity: count}`` of the open Critical/Major threads.
    threads: Counter[str] = field(default_factory=Counter)
    #: ``{severity: count}`` of the Critical/Major findings in the newest review body.
    body: Counter[str] = field(default_factory=Counter)
    #: ``{label: count}`` of every other open finding, threads and body together.
    non_blocking: Counter[str] = field(default_factory=Counter)

    ORDER = ("Critical", "Major", "Minor", "Trivial", "Nitpick")

    @classmethod
    def count(
        cls, threads: Iterable[ReviewThread], body: Iterable[BodyFinding]
    ) -> FindingTally:
        """Count the open CodeRabbit ``threads`` and the newest review ``body``'s findings."""
        in_threads: Counter[str] = Counter()
        in_body: Counter[str] = Counter()
        rest: Counter[str] = Counter()
        for thread in threads:
            if not thread.open:
                continue
            if thread.severity in SeverityLabel.BLOCKING:
                in_threads[thread.severity] += 1
            else:
                rest[thread.severity or "no severity"] += 1
        for finding in body:
            if finding.severity in SeverityLabel.BLOCKING:
                in_body[finding.severity] += 1
            else:
                rest[finding.label] += 1
        return cls(in_threads, in_body, rest)

    @property
    def blocking(self) -> int:
        """How many Critical/Major findings are open."""
        return sum(self.threads.values()) + sum(self.body.values())

    def blocking_text(self) -> str:
        """``0 Critical/Major open``, or the count with where each one is."""
        if not self.blocking:
            return "0 Critical/Major open"
        where = [
            f"{n} {label} in {'a thread' if n == 1 else 'threads'}"
            for label, n in self._ordered(self.threads)
        ]
        where += [
            f"{n} {label} finding{'' if n == 1 else 's'} in the review body"
            for label, n in self._ordered(self.body)
        ]
        return f"{self.blocking} Critical/Major open: {', '.join(where)}"

    def text(self) -> str:
        """The whole line: the blocking count, then the non-blocking ones."""
        if not self.non_blocking:
            return f"{self.blocking_text()}; no non-blocking finding open"
        rest = ", ".join(
            f"{n} {label}" for label, n in self._ordered(self.non_blocking)
        )
        return (
            f"{self.blocking_text()}; non-blocking open: {rest} (logged to Tech debt)"
        )

    @classmethod
    def _ordered(cls, counts: Counter[str]) -> list[tuple[str, int]]:
        """Severities in their order, then any other label alphabetically."""
        rank = {label: index for index, label in enumerate(cls.ORDER)}
        return sorted(counts.items(), key=lambda item: (rank.get(item[0], 99), item[0]))
