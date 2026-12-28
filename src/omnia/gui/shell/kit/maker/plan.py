"""The steps of the work under way, as the window shows them (:class:`WorkPlan`). Pure.

The work says a stage, how much of it is done and out of how much. The learner sees one bar for all
of it, which only goes forward, the steps done and to come, and one sentence.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import Text, tr


@dataclass(frozen=True)
class WorkStep:
    """One step.

    Attributes:
        name: What it is called.
        stages: The stages of the work that belong to it.
        weight: How long it takes, held against the others.
    """

    name: Text
    stages: tuple[Text, ...]
    weight: float = 1.0


class WorkPlan:
    """Where the work is.

    Args:
        steps: The steps there will be, in order.
        sentences: What is said during a stage once it is known how much there is of it, with
            ``{at}`` (the one at hand, from 1) and ``{total}``; a stage not in it says itself.
    """

    def __init__(
        self, steps: Sequence[WorkStep], sentences: Mapping[Text, Text]
    ) -> None:
        self._steps = tuple(steps)
        self._sentences = sentences
        self._now = 0
        self._share = 0.0

    def start(self, said: str) -> dict[str, Any]:
        """The page's state before the work has said anything: ``said`` stands there."""
        return self._payload(said, moving=True)

    def at(self, stage: Text, done: int, total: int) -> dict[str, Any]:
        """The page's state while ``stage`` has ``done`` of ``total`` (0: not known) behind it."""
        for number, step in enumerate(self._steps):
            if stage in step.stages:
                self._now = max(self._now, number)
                if number == self._now:
                    self._reach(step, done / total if total else 0.0)
        sentence = self._sentences.get(stage)
        if sentence is None or not total:
            return self._payload(tr(stage), moving=not total)
        return self._payload(
            tr(sentence.format(at=min(done + 1, total), total=total)), moving=False
        )

    def _reach(self, step: WorkStep, share: float) -> None:
        before = sum(s.weight for s in self._steps[: self._now])
        whole = sum(s.weight for s in self._steps)
        # A step's stages follow each other: the second starts from nothing, the bar does not.
        self._share = max(self._share, (before + step.weight * share) / whole)

    def _payload(self, said: str, *, moving: bool) -> dict[str, Any]:
        return {
            "said": said,
            "share": round(self._share, 4),
            # Nobody knows how long it takes: the bar moves, and says no share.
            "moving": moving,
            "steps": [
                {
                    "name": tr(step.name),
                    "state": (
                        "done"
                        if number < self._now
                        else "now" if number == self._now else "later"
                    ),
                }
                for number, step in enumerate(self._steps)
            ],
        }
