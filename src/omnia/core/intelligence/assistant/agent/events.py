"""What an agent run yields while it works, and how it ends (:class:`AgentOutcome`).

:meth:`~.loop.AgentLoop.run` yields, in order: :class:`TextDelta` pieces as the model writes,
:class:`ToolStarted` before each tool runs and :class:`ToolFinished` after, :class:`RoundEnded`
when a model call's tools have all run, and one :class:`AgentOutcome`, last. Text that came in a
round that then asked for tools was the model thinking aloud, not the answer: a caller showing a
draft drops it at the next :class:`ToolStarted`.

Pure: stdlib only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Union

from omnia.core.intelligence.assistant.agent.tool import ToolResult
from omnia.core.intelligence.assistant.agent.tracing import AgentTrace, TraceStep
from omnia.core.intelligence.providers.llm.chat import ChatMessage, ToolCall


@dataclass(frozen=True)
class TextDelta:
    """The next piece of what the model is writing in round :attr:`round`."""

    text: str
    round: int


@dataclass(frozen=True)
class ToolStarted:
    """A tool is about to run; :attr:`label` says so to a person watching."""

    round: int
    call: ToolCall
    label: Any = ""


@dataclass(frozen=True)
class ToolFinished:
    """A tool call was answered (or refused: :attr:`result` says why)."""

    round: int
    call: ToolCall
    result: ToolResult
    step: TraceStep


@dataclass(frozen=True)
class RoundEnded:
    """A model call is over, and the :attr:`tool_calls` it asked for have been answered."""

    round: int
    tool_calls: int


@dataclass(frozen=True)
class AgentOutcome:
    """How the run ended: the model's answer, and everything that led to it.

    Attributes:
        text: The answer as the model wrote it (``""``: it wrote none).
        trace: The steps, the model calls, why it stopped.
        messages: The whole conversation, the answer excluded.
    """

    text: str
    trace: AgentTrace = field(default_factory=AgentTrace)
    messages: tuple[ChatMessage, ...] = ()


#: What :meth:`~.loop.AgentLoop.run` yields.
AgentEvent = Union[TextDelta, ToolStarted, ToolFinished, RoundEnded, AgentOutcome]
