# omnia-user-tool: {"prompt": "Định dạng nghĩa tiếng Việt: in đậm + gạch chân nghĩa đầu tiên.\nVí dụ:\nkinh khủng, khủng khiếp\n-> <b><u>kinh khủng</u></b>, khủng khiếp"}
from __future__ import annotations

import re
from typing import ClassVar

from pydantic import Field

from omnia.core.config.base import PersistedModel
from omnia.plugins.smart_notes.engine.generators import GenerationResult
from omnia.plugins.smart_notes.engine.tools import (
    Empty,
    NotApplicable,
    Produced,
    Tool,
    ToolContext,
    ToolOutcome,
    ToolRequest,
    register_tool,
)


class FormatPrimaryMeaningParams(PersistedModel):
    """Options for the primary-meaning formatter."""

    source_field: str = Field("", description="Field holding the comma-separated meanings.")


@register_tool("user:format-primary-meaning")
class FormatPrimaryMeaningTool(Tool):
    """Bold + underline the first meaning of a comma-separated list; leave the rest as is."""

    name: ClassVar[str] = "user:format-primary-meaning"
    label: ClassVar[str] = "Format Primary Meaning"
    description: ClassVar[str] = "Wrap the first comma-separated meaning in <b><u>…</u></b>."
    kinds: ClassVar[frozenset[str]] = frozenset({"text"})
    deterministic: ClassVar[bool] = True
    params_model: ClassVar[type[PersistedModel]] = FormatPrimaryMeaningParams

    @classmethod
    def referenced_fields(cls, params):
        name = str(params.get("source_field", "") or "").strip()
        return [name] if name else []

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        name = str(request.params.get("source_field", "") or "").strip()
        value = _field_value(request.fields, name) if name else ""
        text = re.sub(r"<[^>]+>", "", value).replace("&nbsp;", " ").strip()
        if not text:
            return NotApplicable("the source field is empty")
        parts = [p.strip() for p in re.split(r"\s*[,;]\s*", text) if p.strip()]
        if not parts:
            return Empty("no meaning to format")
        head = f"<b><u>{parts[0]}</u></b>"
        return Produced(GenerationResult("text", text=", ".join([head, *parts[1:]])))


def _field_value(fields, name):
    """Read a note field case-insensitively."""
    for key, value in fields.items():
        if key.strip().lower() == name.strip().lower():
            return str(value)
    return ""
