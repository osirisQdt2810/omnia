"""The tools one agent run may call, and the check every call passes before it runs.

:class:`ToolRegistry` holds tools by name, gives the model their specs, and answers the question
the loop asks of every call: may it run, and if not, why (an unknown name, arguments missing or
of the wrong type)? A registry made ``read_only`` refuses, at registration, any tool that is
not: the Assistant's agent can read the learner's collection and never change it (ADR-070).

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any, Optional

from omnia.core.intelligence.assistant.agent.tool import Tool
from omnia.core.intelligence.providers.llm.chat import ToolCall, ToolSpec

#: A JSON Schema type, as Python sees the value (``bool`` is not a number here).
_TYPES: Mapping[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "object": (dict,),
    "array": (list,),
}


class ToolRegistry:
    """Tools by name (see the module docstring).

    Args:
        read_only: Refuse any tool that is not read-only.
    """

    def __init__(self, *, read_only: bool = True) -> None:
        self._read_only = read_only
        self._tools: dict[str, Tool] = {}

    @property
    def read_only(self) -> bool:
        """Whether only read-only tools may be registered."""
        return self._read_only

    def register(self, tool: Tool) -> None:
        """Add ``tool``.

        Raises:
            ValueError: It has no name, its name is taken, or it is not read-only in a
                read-only registry.
        """
        if not tool.name:
            raise ValueError(f"{type(tool).__name__} has no name")
        if tool.name in self._tools:
            raise ValueError(f"a tool named {tool.name!r} is already registered")
        if self._read_only and not tool.read_only:
            raise ValueError(
                f"{tool.name!r} is not read-only, and this registry only allows reading"
            )
        self._tools[tool.name] = tool

    def __len__(self) -> int:
        return len(self._tools)

    def __contains__(self, name: object) -> bool:
        return name in self._tools

    @property
    def names(self) -> tuple[str, ...]:
        """Every tool's name, in the order they were registered."""
        return tuple(self._tools)

    def get(self, name: str) -> Optional[Tool]:
        """The tool called ``name``, or None."""
        return self._tools.get(name)

    def specs(self, allowed: Optional[Collection[str]] = None) -> tuple[ToolSpec, ...]:
        """The specs the model is offered: every tool, or only the ``allowed`` ones."""
        return tuple(
            tool.spec()
            for name, tool in self._tools.items()
            if allowed is None or name in allowed
        )

    def check(self, call: ToolCall) -> str:
        """Why ``call`` cannot run (``""``: it can): an unknown tool, unreadable or missing
        arguments, or one of the wrong type. Said to the model, which may try again."""
        tool = self._tools.get(call.name)
        if tool is None:
            known = ", ".join(self._tools) or "none"
            return f"there is no tool named {call.name!r}; the tools are: {known}"
        if call.error:
            return f"{call.name}: {call.error}"
        return self._check_arguments(tool, call.arguments)

    @staticmethod
    def _check_arguments(tool: Tool, arguments: Mapping[str, Any]) -> str:
        schema = tool.parameters
        properties = schema.get("properties", {}) or {}
        for name in schema.get("required", ()) or ():
            if arguments.get(name) in (None, ""):
                return f"{tool.name}: the argument {name!r} is required"
        for name, value in arguments.items():
            expected = properties.get(name)
            if not isinstance(expected, Mapping):
                return f"{tool.name}: there is no argument {name!r}"
            kind = expected.get("type")
            types = _TYPES.get(kind) if isinstance(kind, str) else None
            if value is None or types is None:
                continue
            if isinstance(value, bool) and bool not in types:
                return f"{tool.name}: {name!r} must be a {kind}"
            if not isinstance(value, types):
                return f"{tool.name}: {name!r} must be a {kind}"
        return ""
