# omnia-user-tool: {"prompt": "Lấy 1 từ cho card Word web: synonym gần nghĩa nhất (đầu danh sách), antonym trái nghĩa nhất (cuối danh sách), hoặc các dạng word family.\nVí dụ: Synonyms = benefit, asset, edge -> benefit"}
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

_POS = ("noun", "verb", "adjective", "adverb")


class PickRelationParams(PersistedModel):
    """Options for the relation picker."""

    source_field: str = Field("", description="List field: Synonyms, Antonyms or Word (family).")
    explained_field: str = Field("", description="Its explained twin (for the Vietnamese gloss).")
    which: str = Field("first", description="first (closest synonym) or last (most opposite antonym).")
    part: str = Field("word", description="word, vi (its Vietnamese gloss) or family (the other forms).")
    word_field: str = Field("Word", description="The head word (left out of the family forms).")


@register_tool("user:pick-relation")
class PickRelationTool(Tool):
    """One relation of the word as plain text, for the Word web card."""

    name: ClassVar[str] = "user:pick-relation"
    label: ClassVar[str] = "Pick Relation"
    description: ClassVar[str] = "Closest synonym / most opposite antonym / family forms, as plain text."
    kinds: ClassVar[frozenset[str]] = frozenset({"text"})
    deterministic: ClassVar[bool] = True
    params_model: ClassVar[type[PersistedModel]] = PickRelationParams

    @classmethod
    def referenced_fields(cls, params):
        return [str(params.get(k, "") or "").strip() for k in ("source_field", "explained_field", "word_field")
                if str(params.get(k, "") or "").strip()]

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        p = request.params
        source = _field_value(request.fields, str(p.get("source_field", "")))
        entries = _items(source)
        if not entries:
            return NotApplicable("the source list is empty")
        part = str(p.get("part", "word") or "word")
        if part == "family":
            head = _plain(_field_value(request.fields, str(p.get("word_field", "Word")))).lower()
            forms = []
            for entry in entries:
                m = re.match(r"^(\w+)\s*:\s*([^()]+?)\s*(?:\(([^()]*)\))?$", entry)
                if m and m.group(1).lower() in _POS and m.group(2).strip().lower() != head \
                        and len(m.group(2).split()) <= 3:
                    forms.append(f"{m.group(1).lower()}: {m.group(2).strip()}")
            return Produced(GenerationResult("text", text=" · ".join(forms[:4]))) if forms else Empty("no other forms")
        words = [re.sub(r"\s*\(.*$", "", e).strip() for e in entries]
        word = words[-1] if str(p.get("which", "first")) == "last" else words[0]
        if part == "word":
            return Produced(GenerationResult("text", text=word))
        for entry in _items(_field_value(request.fields, str(p.get("explained_field", "")))):
            head = entry.split(":", 1)[0]
            if re.sub(r"\s*\(.*$", "", head).strip().lower() == word.lower():
                parens = re.findall(r"\(([^()]*)\)", head)
                if len(parens) >= 2:
                    return Produced(GenerationResult("text", text=parens[-1].strip()))
        return Empty("no Vietnamese gloss for it")


def _items(value):
    return [_plain(li) for li in re.findall(r"<li\b[^>]*>(.*?)</li>", value or "", re.S | re.I) if _plain(li)]


def _plain(value):
    text = html.unescape(re.sub(r"<!--.*?-->|<[^>]+>", " ", value or ""))
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _field_value(fields, name):
    for key, value in fields.items():
        if key.strip().lower() == name.strip().lower():
            return str(value)
    return ""
