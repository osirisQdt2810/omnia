"""A tool an agent may call, and what it answers (:class:`Tool`, :class:`ToolResult`).

A tool is a class that owns its name, its description for the model, its arguments as a JSON
Schema, whether it only reads, and how it runs. The agent loop (:mod:`.loop`) asks the model which
tools to call, runs them, and sends each :class:`ToolResult` back as an observation (ADR-070).

Pure: stdlib only.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, ClassVar

from omnia.core.intelligence.providers.llm.chat import ToolSpec


@dataclass(frozen=True)
class ToolResult:
    """What one tool call answered.

    Attributes:
        content: What the model is shown (it may be cut to the policy's size).
        sources: What the content was read from, opaque to the agent (the caller's citation
            refs: a note, a guide section, a template); collected into the trace.
        truncated: The tool left part of what it found out.
        error: The call could not be answered; ``content`` says why (the model may try again).
        tail: ``content``'s own closing part, that a cut to fit the policy's size must never
            touch (a tool's own trailer line, said last on purpose — e.g. naming the markers
            to cite). The agent cuts ``content``'s *body* instead, so a long observation still
            ends the way the tool meant it to.
    """

    content: str
    sources: tuple[Any, ...] = ()
    truncated: bool = False
    error: bool = False
    tail: str = ""

    @classmethod
    def failure(cls, message: str) -> ToolResult:
        """A result saying why the call could not be answered."""
        return cls(content=f"ERROR: {message}", error=True)


class Tool(ABC):
    """One thing an agent can do (see the module docstring).

    Subclasses set the class attributes and implement :meth:`run`. :attr:`read_only` is a
    promise the registry enforces for a read-only policy: a tool that changes anything says so,
    and is refused where only reading is allowed.
    """

    #: How the model calls it (``search_notes``): letters, digits and ``_``.
    name: ClassVar[str] = ""
    #: What it does and when to use it, written for the model (English).
    description: ClassVar[str] = ""
    #: Its arguments, a JSON Schema object (``properties``, ``required``).
    parameters: ClassVar[Mapping[str, Any]] = {"type": "object", "properties": {}}
    #: It changes nothing (a read-only policy refuses any other tool).
    read_only: ClassVar[bool] = True

    def spec(self) -> ToolSpec:
        """The tool as the model is told about it."""
        return ToolSpec(self.name, self.description, dict(self.parameters))

    def label(self, arguments: Mapping[str, Any]) -> Any:
        """What a person watching is told while it runs ("Searching your notes…").

        The caller decides the type (the Assistant's tools return an EN/VI pair); ``""`` by
        default, which says nothing.
        """
        return ""

    @abstractmethod
    def run(self, arguments: Mapping[str, Any]) -> ToolResult:
        """Run the tool with arguments already checked against :attr:`parameters`."""
