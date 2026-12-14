"""One reviewer of the chain (:class:`ReviewSource`): the template every source follows.

:meth:`ReviewSource.review` is final: **fetch** the source's material for the head (the bot's
review, a model's answers; an early decision or a fall-through is raised as :class:`Decided`),
**parse** it into :class:`~review_gate.findings.finding.RawFinding`\\ s, **normalise** each
(the source's severity labels onto :class:`~review_gate.findings.severity.Severity`), and
**conclude** the chain entry's :class:`~review_gate.verdict.outcome.Outcome`. A subclass
supplies the three abstract steps and its id (``NAME``), its severity words and how it is built
from a run's :class:`SourceContext`.

Pure apart from what the subclasses' steps do.
"""

from __future__ import annotations

import dataclasses
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, ClassVar, final

from review_gate.findings.finding import RawFinding
from review_gate.findings.severity import WORDS, Severity
from review_gate.verdict.outcome import Outcome


class Decided(Exception):  # noqa: N818 - control flow (an early outcome), not an error
    """A step settled the entry early (a reused result, a fall-through, an outage)."""

    def __init__(self, outcome: Outcome) -> None:
        super().__init__(outcome.reason)
        self.outcome = outcome


@dataclass
class SourceContext:
    """What one gate run hands every source it builds."""

    api: Any
    head: str
    #: The action's environment (timings, keys, model overrides).
    env: Mapping[str, str] = field(default_factory=dict)
    #: Shared by the model entries of the run (``review_gate.sources.models``).
    settings: Any = None
    coverage: Any = None
    #: The audit of resolved findings and the cross-check of new ones (may be ``None``).
    audit: Any = None
    confirmer: Any = None
    #: Seconds to wait between two polls, and the clock and sleep (fakes in tests).
    clock: Callable[[], float] | None = None
    sleep: Callable[[float], None] | None = None

    def minutes(self, variable: str, default: float) -> float:
        """An environment timing in minutes, as seconds."""
        return float(self.env.get(variable) or default) * 60


class ReviewSource(ABC):
    """One chain entry: call it for its :class:`Outcome`."""

    #: The chain id (``cubic``, ``gemini`` …); ``@register`` keys the registry on it.
    NAME: ClassVar[str] = ""
    #: The source as the report names it.
    LABEL: ClassVar[str] = ""
    #: Lower-case severity labels of this source -> the gate's severity names.
    SEVERITIES: ClassVar[Mapping[str, str]] = WORDS
    #: Whether files it leaves unreviewed go on to the next relay entry (the model sources).
    RELAY: ClassVar[bool] = False

    @classmethod
    def build(cls, context: SourceContext) -> ReviewSource:
        """This source for one run."""
        return cls()

    def __call__(self) -> Outcome:
        """The chain calls a source for its outcome."""
        return self.review()

    @final
    def review(self) -> Outcome:
        """Fetch, parse, normalise and conclude, in that order (never overridden)."""
        try:
            raw = self.fetch()
            findings = [self.normalise(finding) for finding in self.parse(raw)]
            return self.conclude(raw, findings)
        except Decided as early:
            return early.outcome

    def map_severity(self, label: object) -> Severity | None:
        """The gate's severity for one of this source's labels."""
        return Severity.from_label(label, self.SEVERITIES)

    def normalise(self, finding: RawFinding) -> RawFinding:
        """``finding`` with its severity in the gate's words (unknown labels kept)."""
        severity = self.map_severity(finding.severity)
        if severity is None or severity.value == finding.severity:
            return finding
        return dataclasses.replace(finding, severity=severity.value)

    @abstractmethod
    def fetch(self) -> Any:
        """This source's material for the head; raise :class:`Decided` to end early."""

    @abstractmethod
    def parse(self, raw: Any) -> list[RawFinding]:
        """The findings in the fetched material."""

    @abstractmethod
    def conclude(self, raw: Any, findings: list[RawFinding]) -> Outcome:
        """The entry's outcome from the material and its normalised findings."""
