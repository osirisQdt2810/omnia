"""How far one agent run may go: rounds, calls, size, time, and which tools (:class:`AgentPolicy`).

Small local models (omnia-infer's qwen3 on a CPU, an 8,192-token request) are the hard case the
defaults are sized for (ADR-070):

* **rounds**: at most :attr:`AgentPolicy.max_rounds` model calls in all; the last is offered no
  tool, so it must answer from what it has read;
* **calls**: at most :attr:`AgentPolicy.max_calls` tool calls in one round (more are answered
  with an error, not run);
* **size**: one observation is cut to :attr:`AgentPolicy.observation_chars` (three guide
  sections of 1,500 characters fit), one round's to :attr:`AgentPolicy.round_chars`; once the
  conversation is estimated over :attr:`AgentPolicy.input_tokens`, no more tools are offered.
  So the last request is at most about 6,000 + 1,400 tokens (one round's results), and with
  a 500-token answer it fits omnia-infer's 8,192;
* **time**: past :attr:`AgentPolicy.timeout_s` seconds, no more tools are offered;
* **tools**: only :attr:`AgentPolicy.allowed_tools` (all registered ones when None).

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class AgentPolicy:
    """The limits of one agent run (see the module docstring)."""

    max_rounds: int = 4
    max_calls: int = 4
    observation_chars: int = 4600
    round_chars: int = 4800
    #: What each observation is cut to when the server refuses a request as too long.
    shrunk_chars: int = 900
    input_tokens: int = 6000
    timeout_s: float = 120.0
    temperature: float = 0.2
    max_tokens: int = 500
    allowed_tools: Optional[frozenset[str]] = None

    def allows(self, name: str) -> bool:
        """Whether the tool called ``name`` may be offered and run."""
        return self.allowed_tools is None or name in self.allowed_tools

    def offered(self, names: Collection[str]) -> tuple[str, ...]:
        """The ones of ``names`` that may be offered, in their order."""
        return tuple(name for name in names if self.allows(name))
