"""How each model source's findings fared on one PR (:class:`PrecisionTally`).

Per source: findings dropped as unverifiable and Critical/Major ones not confirmed by a second
provider (recorded in a model source's posted reviews, or in the confirmation replies on a
hosted bot's threads), threads an adjudicator ruled not a defect, and threads resolved after a commit changed the lines they flagged. The gate report
shows it in its footer, so the chain's order can be tuned on data.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence

from review_gate.adjudication.verdict import Adjudication
from review_gate.findings.thread import SourceThread
from review_gate.publish.review import PostedReview

KINDS = ("unverifiable", "unconfirmed", "not a defect", "fixed")


class PrecisionTally:
    """The counts, per source, in the order the sources first appear."""

    def __init__(self) -> None:
        self._counts: dict[str, Counter[str]] = {}

    @classmethod
    def count(
        cls,
        reviews: Sequence[PostedReview],
        threads: Sequence[SourceThread],
        fixed: Callable[[SourceThread], bool],
        confirmations: bool = True,
    ) -> PrecisionTally:
        """Tally the PR's model reviews and threads; ``fixed`` says whether a resolved
        thread's flagged lines changed after it. ``confirmations=False`` leaves out the
        confirmation verdicts of OPEN threads (a caller that counts them as it judges them);
        a resolved thread's is kept, the one record of it left."""
        tally = cls()
        for review in reviews:
            tally.add(review.source, "unverifiable", review.unverifiable)
            tally.add(review.source, "unconfirmed", review.unconfirmed)
        for thread in threads:
            if not thread.ours:
                continue
            tally.add(thread.source, "", 0)
            verdict = Adjudication.latest(thread.replies)
            counted_by_caller = not confirmations and not thread.resolved
            if verdict is not None and verdict.confirmation and counted_by_caller:
                verdict = None
            if verdict is not None and verdict.clears:
                kind = "unconfirmed" if verdict.confirmation else "not a defect"
                tally.add(thread.source, kind, 1)
            elif thread.resolved and fixed(thread):
                tally.add(thread.source, "fixed", 1)
        return tally

    def add(self, source: str, kind: str, n: int) -> None:
        """Count ``n`` findings of ``source`` as ``kind`` (an empty kind just names it)."""
        counts = self._counts.setdefault(source, Counter())
        if kind and n:
            counts[kind] += n

    def text(self) -> str:
        """``openrouter: 2 unverifiable, 1 not a defect · groq: none``; empty when no
        source has a finding or a review."""
        parts = []
        for source, counts in self._counts.items():
            named = [f"{counts[kind]} {kind}" for kind in KINDS if counts[kind]]
            parts.append(f"{source}: {', '.join(named) if named else 'none'}")
        return " · ".join(parts)
