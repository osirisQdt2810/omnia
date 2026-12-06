"""What one agent run did, step by step: for the log and for the citations (:class:`AgentTrace`).

Each :class:`TraceStep` is one tool call: which tool, its argument NAMES (values may be the
learner's words, so :meth:`AgentTrace.summary` never writes them), how much it returned, how long
it took, and what it was read from. The caller collects the sources into the answer's citations;
the log gets the summary.

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class TraceStep:
    """One tool call of a run.

    Attributes:
        round: The model call that asked for it (1 for the first).
        tool: The tool's name, as the model wrote it.
        arguments: Its arguments, as read.
        chars: How long the observation sent back was.
        seconds: How long the tool ran.
        error: Why it could not run, or what it failed with (``""``: it ran).
        truncated: The observation was cut.
        sources: What its result was read from.
    """

    round: int
    tool: str
    arguments: Mapping[str, Any] = field(default_factory=dict)
    chars: int = 0
    seconds: float = 0.0
    error: str = ""
    truncated: bool = False
    sources: tuple[Any, ...] = ()


class AgentTrace:
    """The steps of one run, the model calls' times, and why it stopped."""

    def __init__(self) -> None:
        self.steps: list[TraceStep] = []
        self.model_seconds: list[float] = []
        self.rounds = 0
        self.stop_reason = ""
        self._usage: dict[str, int] = {}

    def add(self, step: TraceStep) -> None:
        """Record one tool call."""
        self.steps.append(step)

    def model_call(self, seconds: float, usage: Optional[Mapping[str, int]]) -> None:
        """Record one model call: its time and its token usage (added up)."""
        self.rounds += 1
        self.model_seconds.append(seconds)
        for key, value in (usage or {}).items():
            self._usage[key] = self._usage.get(key, 0) + int(value)

    @property
    def usage(self) -> Optional[dict[str, int]]:
        """Every model call's usage, added up (None when none was reported)."""
        return dict(self._usage) if self._usage else None

    def sources(self) -> tuple[Any, ...]:
        """Every source a step read, in order, each once."""
        found: list[Any] = []
        for step in self.steps:
            for source in step.sources:
                if source not in found:
                    found.append(source)
        return tuple(found)

    def summary(self) -> str:
        """One log line: rounds, why it stopped, each step without its argument values."""
        steps = ", ".join(
            f"{s.tool}({','.join(sorted(s.arguments))})"
            f"={s.chars}c/{s.seconds:.2f}s{'!' + s.error[:40] if s.error else ''}"
            f"{'+cut' if s.truncated else ''}"
            for s in self.steps
        )
        model = "/".join(f"{seconds:.1f}" for seconds in self.model_seconds)
        return (
            f"{self.rounds} rounds ({model} s), stopped: {self.stop_reason or 'answered'}; "
            f"steps: {steps or 'none'}"
        )
