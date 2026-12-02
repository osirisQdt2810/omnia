# omnia-user-tool: {"prompt": "Lấy riêng nghĩa chính (phần in đậm + gạch chân) để đọc thành audio.\nVí dụ:\n<b><u>vô ý</u></b>, không chú ý\n-> vô ý"}
from __future__ import annotations

import html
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

# The primary meaning is the text that is BOTH bold and underlined, nested either way round.
_PRIMARY = re.compile(
    r"<b\b[^>]*>\s*<u\b[^>]*>(.*?)</u>\s*</b>|<u\b[^>]*>\s*<b\b[^>]*>(.*?)</b>\s*</u>",
    re.I | re.S,
)


class ExtractPrimaryMeaningParams(PersistedModel):
    """Options for the primary-meaning extractor."""

    source_field: str = Field(
        "", description="Field whose bold + underlined part is the primary meaning."
    )


@register_tool("user:extract-primary-meaning")
class ExtractPrimaryMeaningTool(Tool):
    """The bold + underlined part of a field as plain text; the first comma-separated
    meaning when nothing is marked."""

    name: ClassVar[str] = "user:extract-primary-meaning"
    label: ClassVar[str] = "Extract Primary Meaning"
    description: ClassVar[str] = "Plain text of the <b><u>…</u></b> part (else the first meaning)."
    kinds: ClassVar[frozenset[str]] = frozenset({"text"})
    deterministic: ClassVar[bool] = True
    params_model: ClassVar[type[PersistedModel]] = ExtractPrimaryMeaningParams

    @classmethod
    def referenced_fields(cls, params):
        name = str(params.get("source_field", "") or "").strip()
        return [name] if name else []

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        name = str(request.params.get("source_field", "") or "").strip()
        value = _field_value(request.fields, name) if name else ""
        if not _plain(value):
            return NotApplicable("the source field is empty")
        match = _PRIMARY.search(value)
        if match:
            text = _plain(match.group(1) or match.group(2) or "")
        else:
            parts = [p.strip() for p in re.split(r"\s*[,;]\s*", _plain(value)) if p.strip()]
            text = parts[0] if parts else ""
        if not text:
            return Empty("no primary meaning to extract")
        return Produced(GenerationResult("text", text=text))


def _plain(value):
    """Text without tags, entities decoded, spaces collapsed."""
    text = html.unescape(re.sub(r"<[^>]+>", "", value or ""))
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _field_value(fields, name):
    """Read a note field case-insensitively."""
    for key, value in fields.items():
        if key.strip().lower() == name.strip().lower():
            return str(value)
    return ""
