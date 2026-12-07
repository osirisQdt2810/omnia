"""The registered ``cloze`` tool (:class:`ClozeTool`), and the field defaults it reads."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Optional

from pydantic import BaseModel

from omnia.core.language.i18n import Text
from omnia.core.language.notes.text import strip_markup
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.engine.rules import rule_source_fields
from omnia.plugins.intelligence.smart_notes.engine.tools.base import (
    NotApplicable,
    Produced,
    Tool,
    ToolOutcome,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import register_tool
from omnia.plugins.intelligence.smart_notes.toolbox.cloze.params import ClozeParams
from omnia.plugins.intelligence.smart_notes.toolbox.cloze.rewriter import ClozeRewriter

if TYPE_CHECKING:
    from collections.abc import Mapping

    from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule
    from omnia.plugins.intelligence.smart_notes.engine.tools.base import (
        ToolContext,
        ToolRequest,
    )


@register_tool("cloze")
class ClozeTool(Tool):
    """Hides a word inside a sentence field behind a letter hint — deterministic, no provider."""

    name: ClassVar[str] = "cloze"
    label: ClassVar[str] = Text("Cloze", "Cloze")
    description: ClassVar[str] = Text(
        "Hide the word inside a sentence — as a letter hint (s______) or as Anki's "
        "{{c1::…}} markup, whichever the Format option says. No AI call. Declines (and lets "
        "the next tool try) when the word is not in the sentence.",
        "Ẩn từ trong một câu — bằng gợi ý chữ cái (s______) hoặc bằng markup {{c1::…}} của "
        "Anki, tùy tùy chọn Định dạng. Không gọi AI. Bỏ qua (để công cụ kế tiếp thử) khi từ "
        "không có trong câu.",
    )
    kinds: ClassVar[frozenset[str]] = frozenset({"text"})
    deterministic: ClassVar[bool] = True
    # String surgery on the note's own fields — no provider, so a row whose whole chain is this
    # tool has nothing to configure in Provider/Model/Voice.
    uses_provider: ClassVar[bool] = False
    # The two fields the target is DERIVED from — they are what makes this tool's output a
    # function of two other fields, and what the dependency graph draws its edges from. Left
    # blank they resolve to a fallback the picker cannot show, so a user reading the row cannot
    # tell what will be clozed; the runtime keeps the fallbacks for chains synced from older
    # releases, but a chain edited HERE must name both.
    required_params: ClassVar[frozenset[str]] = frozenset(
        {"sentence_field", "word_field"}
    )
    params_model: ClassVar[Optional[type[BaseModel]]] = ClozeParams

    @classmethod
    def reads_prompt(cls, params: Mapping[str, object]) -> bool:
        """Only when ``sentence_field`` is blank, where the prompt IS how the sentence is found.

        With the param set this tool does string surgery on two named fields and never looks at
        the prompt, so a prompt left over from before the chain was configured must not keep
        adding dependency edges (see :meth:`Tool.reads_prompt`).
        """
        return not str(params.get("sentence_field", "") or "").strip()

    @classmethod
    def referenced_fields(cls, params: Mapping[str, object]) -> list[str]:
        """Return the fields the params NAME, so they become real dependency edges.

        Only the explicitly configured names: the defaults resolve to the rule's own prompt
        refs (already prerequisites) or to the note type's base field (always present), so
        neither adds an edge.
        """
        names = [
            str(params.get("sentence_field", "") or "").strip(),
            str(params.get("word_field", "") or "").strip(),
        ]
        return [name for name in names if name]

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        """Cloze the sentence field for this rule's note, or decline.

        Declines (:class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.NotApplicable`) when the
        sentence or the word is blank, or when the word — in any of its forms — does not occur
        in the sentence. Both are the fall-through the ``[cloze, ai]`` chain is built on, so the
        reason names the word and the field it looked in.
        """
        rule = request.rule
        params = request.params
        sentence_field = str(params.get("sentence_field", "") or "").strip() or (
            default_source_field(rule)
        )
        word_field = str(params.get("word_field", "") or "").strip() or (
            default_word_field(rule)
        )
        sentence = field_value(request.fields, sentence_field)
        word = strip_markup(
            field_value(request.fields, word_field), keep_line_breaks=False
        ).strip()
        if not strip_markup(sentence).strip():
            return NotApplicable(_nothing_to_cloze(sentence_field, word=False))
        if not word:
            return NotApplicable(_nothing_to_cloze(word_field, word=True))
        if sentence_field.strip().lower() == word_field.strip().lower():
            # Both default independently — sentence_field to the rule's first prompt ref and
            # word_field to the note type's base field — so a rule whose only ref IS the base
            # field lands on the same field twice. Clozing a word inside itself just yields
            # "{{c1::word}}", which is not a card; decline so the chain can fall through.
            return NotApplicable(
                Text(
                    "the sentence and the word would both come from {field}",
                    "câu và từ sẽ cùng lấy từ {field}",
                ).format(field=repr(sentence_field))
            )
        clozed = ClozeRewriter(
            word,
            mask=str(params.get("mask", "") or ""),
            separate_cards=bool(params.get("separate_cards", False)),
        ).rewrite(sentence)
        if clozed is None:
            return NotApplicable(
                Text(
                    "{word} (and its word forms) is not in {field}",
                    "{word} (và các dạng của nó) không có trong {field}",
                ).format(word=repr(word), field=repr(sentence_field))
            )
        return Produced(GenerationResult("text", text=clozed))


def default_source_field(rule: SmartNotesFieldRule) -> str:
    """The field a cloze-ish tool reads when its param is blank: first prompt ref, else the base.

    Reads the rule's derived sources through
    :func:`~omnia.plugins.intelligence.smart_notes.engine.rules.rule_source_fields` — the same "what does
    this field read" helper the graph and ordering use — so the default can never point
    somewhere the dependency graph does not already know about. Shared with ``cloze_audio``,
    whose ``source_field`` must default identically or the pair would read different fields on
    the same note.
    """
    sources = rule_source_fields(rule)
    return sources[0] if sources else (rule.base_field or rule.source_field)


def default_word_field(rule: SmartNotesFieldRule) -> str:
    """The field holding the word to hide when the param is blank: the note type's base field."""
    return rule.base_field or rule.source_field


def field_value(fields: Mapping[str, str], name: str) -> str:
    """Return ``fields[name]``, matching case-insensitively (Anki field names are).

    Mirrors how the service's block gate compares prerequisite names, so a chain configured
    with "sentence" finds the note's "Sentence" instead of silently declining.
    """
    if not name:
        return ""
    if name in fields:
        return str(fields[name])
    lowered = name.strip().lower()
    for key, value in fields.items():
        if key.strip().lower() == lowered:
            return str(value)
    return ""


def _nothing_to_cloze(field: str, *, word: bool) -> str:
    """Why ``cloze`` declined: the field it reads (or, unnamed, which one) is empty."""
    if field:
        return Text(
            "nothing to cloze — {field} is empty",
            "không có gì để cloze — {field} trống",
        ).format(field=field)
    if word:
        return Text(
            "nothing to cloze — the word field is empty",
            "không có gì để cloze — field từ trống",
        )
    return Text(
        "nothing to cloze — the sentence field is empty",
        "không có gì để cloze — field câu trống",
    )
