# omnia-user-tool: {"prompt": "Với input là field của 1 sound, tôi cần extract file name của nó.\nVí dụ:\n[sound:4000B6_overdose_meaning.mp3]\n-> 4000B6_overdose_meaning.mp3"}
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


class ExtractAudioFileNameParams(PersistedModel):
    """Options for extracting audio filename tool."""

    source_field: str = Field(
        "", description="Field holding the sound reference. Blank = this rule's first prompt reference."
    )


@register_tool("user:extract-audio-file-name")
class ExtractAudioFileNameTool(Tool):
    """Extracts the file name from an audio/sound field tag or path."""

    name: ClassVar[str] = "user:extract-audio-file-name"
    label: ClassVar[str] = "Extract Audio Filename"
    description: ClassVar[str] = "Extract the file name of an audio file from a sound tag or field."
    kinds: ClassVar[frozenset[str]] = frozenset({"text"})
    deterministic: ClassVar[bool] = True
    params_model: ClassVar[type[PersistedModel]] = ExtractAudioFileNameParams
    input_kinds: ClassVar[dict[str, str]] = {"Sample": "audio"}

    @classmethod
    def referenced_fields(cls, params):
        name = str(params.get("source_field", "") or "").strip()
        return [name] if name else []

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        name = str(request.params.get("source_field", "") or "").strip()
        value = _field_value(request.fields, name) if name else _first_value(request)
        if not value.strip():
            return NotApplicable("the source field is empty")

        # Check for standard Anki audio format: [sound:filename.mp3]
        match = re.search(r"\[sound:\s*([^\]]+?)\s*\]", value, re.IGNORECASE)
        if match:
            filename = match.group(1).strip()
        else:
            # Fallback: remove HTML tags and find standard filename pattern or stripped string
            clean = re.sub(r"<[^>]+>", "", value).strip()
            file_match = re.search(r"([^\s\\/]+\.[a-zA-Z0-9]{2,4})", clean)
            if file_match:
                filename = file_match.group(1).strip()
            elif clean:
                filename = clean
            else:
                return Empty("no audio filename found in the field")

        if not filename:
            return Empty("extracted filename is empty")

        return Produced(GenerationResult("text", text=filename))


def _field_value(fields, name):
    """Read a note field case-insensitively."""
    for key, value in fields.items():
        if key.strip().lower() == name.strip().lower():
            return str(value)
    return ""


def _first_value(request):
    """Fall back to the field this rule's prompt references first, else the base field."""
    from omnia.plugins.smart_notes.engine.rules import rule_source_fields

    sources = rule_source_fields(request.rule)
    fallback = sources[0] if sources else request.rule.base_field
    return _field_value(request.fields, fallback)
