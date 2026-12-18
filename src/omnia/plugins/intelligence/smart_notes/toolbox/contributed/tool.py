"""Tools another plugin offers Smart Notes, run like its own (:class:`ContributedTools`).

A plugin cannot ``@register_tool``: that is importing Smart Notes (ADR-019), and a tool from a
plugin the learner switched off would stay registered for the rest of the session. So a plugin
PUBLISHES its tool under ``smart_notes.tool.<name>`` (:data:`TOOL_SERVICE_PREFIX`) through the
core services registry while it wants it offered, and withdraws it when it does not; this module
reads what is published at the moment it is asked (``services.provided``, ADR-089), so the picker,
the dependency graph and the pipeline all see the same thing, and a withdrawn tool is simply not
installed: a field that uses it keeps it, shown as unavailable, and the pipeline skips it as
``unknown_tool``, as it skips a user tool from another device.

What a contribution is asked for, by NAME (Smart Notes imports nothing of the plugin):

* ``name``, ``label``, ``description``: the tool's stored name and what the picker shows;
* ``kinds``, ``deterministic``, ``uses_provider``, ``required_params``, ``params_model``: as a
  :class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.Tool` declares them (``{"text"}``, False, False, none and None when absent);
* ``run(fields, params) -> str``: the field's new content from the note's fields; ``""`` for
  nothing. It may raise; the attempt is then an error and the chain goes on;
* ``referenced_fields(params) -> list[str]``: the fields it reads (none when absent);
* ``prefill() -> {note type: [{"field", "params"}]}``, optional: the params a field of that note
  type starts with when the learner adds the tool to it.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, text_of
from omnia.plugins.intelligence.smart_notes.engine.tools.base import (
    Empty,
    Produced,
    Tool,
    ToolError,
    ToolOutcome,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.engine.tools.base import (
        ToolContext,
        ToolRequest,
    )

logger = get_logger("smart_notes")

#: Where another plugin publishes a tool: this prefix, then the tool's stored name.
TOOL_SERVICE_PREFIX = "smart_notes.tool."


class ContributedTool(Tool):
    """The :class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.Tool` face of one contribution; :meth:`ContributedTools.get` makes
    one subclass per contribution, with its declarations copied onto the class."""

    #: The published object this class runs.
    contribution: ClassVar[Any] = None

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        """The contribution's text for this note, or :class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.Empty` when it made none.

        Raises:
            ToolError: The contribution raised; its message (a pair, when it has one) is kept.
        """
        from omnia.plugins.intelligence.smart_notes.engine.generators import (
            GenerationResult,
        )

        try:
            text = self.contribution.run(request.fields, request.params)
        except ToolError:
            raise
        except Exception as exc:
            raise ToolError(text_of(exc)) from exc
        if not str(text or "").strip():
            return Empty(
                Text(
                    "the tool made nothing for this note",
                    "công cụ không tạo ra gì cho note này",
                )
            )
        return Produced(GenerationResult("text", text=str(text)))

    @classmethod
    def reads_prompt(cls, params: Mapping[str, Any]) -> bool:
        """Never: a contribution reads the fields it names, not the field's prompt."""
        return False

    @classmethod
    def referenced_fields(cls, params: Mapping[str, Any]) -> list[str]:
        """The fields the contribution says it reads (never raises)."""
        ask = getattr(cls.contribution, "referenced_fields", None)
        if not callable(ask):
            return []
        try:
            return [str(name) for name in ask(params) or ()]
        except Exception:  # a contribution's slip must not abort the note's ordering
            logger.exception("smart_notes: tool %r could not name its fields", cls.name)
            return []

    @classmethod
    def prefill(cls) -> dict[str, Any]:
        """What a field of each note type starts with when the tool is added (``{}``: nothing)."""
        ask = getattr(cls.contribution, "prefill", None)
        if not callable(ask):
            return {}
        try:
            found = ask()
        except Exception:  # advice for the picker, never a reason to lose the tool
            logger.exception("smart_notes: tool %r could not pre-fill", cls.name)
            return {}
        return dict(found) if isinstance(found, Mapping) else {}


class ContributedTools:
    """The tools other plugins publish right now."""

    @staticmethod
    def names() -> list[str]:
        """The stored names of every tool published now."""
        return [
            name[len(TOOL_SERVICE_PREFIX) :]
            for name in services.provided(TOOL_SERVICE_PREFIX)
        ]

    @staticmethod
    def get(name: str) -> Optional[type[Tool]]:
        """The tool published under ``name`` as a :class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.Tool` class, or None.

        Built per question rather than kept: what is published changes when a plugin is
        switched, and a class kept from before would run a withdrawn tool.
        """
        contribution = services.lookup(TOOL_SERVICE_PREFIX + name)
        if contribution is None:
            return None
        declared = {
            "contribution": contribution,
            "name": name,
            "label": getattr(contribution, "label", name),
            "description": getattr(contribution, "description", ""),
            "kinds": frozenset(getattr(contribution, "kinds", ("text",))),
            "deterministic": bool(getattr(contribution, "deterministic", False)),
            "uses_provider": bool(getattr(contribution, "uses_provider", False)),
            "required_params": frozenset(getattr(contribution, "required_params", ())),
            "params_model": getattr(contribution, "params_model", None),
        }
        return type(f"Contributed_{name}", (ContributedTool,), declared)
