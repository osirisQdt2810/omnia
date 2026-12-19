"""Phrase Check offered to Smart Notes as a tool: "Phrase fix" (:class:`PhraseFixTool`).

Smart Notes runs a field's tools when a note is added or regenerated. With "Use as a Smart Notes
tool" on, Phrase Check publishes this object under :data:`TOOL_SERVICE`; Smart Notes lists every
tool published under its ``smart_notes.tool.`` prefix (``core.components.services.provided``)
and offers it in its tool picker. Neither plugin imports the other (ADR-019): the shape below is
read by NAME on the Smart Notes side, like ``PhraseCheckError.user_facing`` is read by Word
Lookup, so it is the contract and its names do not change.

* ``name``, ``label``, ``description``, ``kinds``, ``deterministic``, ``uses_provider``,
  ``required_params`` and ``params_model``: what a Smart Notes tool declares;
* :meth:`PhraseFixTool.run`: the field's new HTML from the note's fields, ``""`` for nothing;
* :meth:`PhraseFixTool.referenced_fields`: the fields it reads, for Smart Notes' order;
* :meth:`PhraseFixTool.prefill`: what a rule of Phrase Check's pane puts in the tool's params
  when the learner adds it to a field of that note type.

It checks the sentence with the SAME checker the clippers and "Fix phrases…" use (the plugin's
``correct``), so one sentence gets one answer everywhere, from the one cache.

Pure: no ``aqt``/``anki``; the checker and the rules are handed in.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, ClassVar

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text
from omnia.core.language.notes.text import strip_markup
from omnia.plugins.intelligence.phrase_check.fixing.policy import FixPolicy, field_key
from omnia.plugins.intelligence.phrase_check.fixing.rules import (
    WRITE_CORRECTED,
    WRITE_LABELS,
    WRITE_MARKED,
    WRITES,
    RuleBook,
)
from omnia.plugins.intelligence.phrase_check.wording.correction import Correction

#: The name the tool is stored under in a field's chain. Persisted (ADR-010): never renamed.
TOOL_NAME = "phrase_fix"
#: The services name it is published under: Smart Notes' prefix, then the tool's name.
TOOL_SERVICE = "smart_notes.tool." + TOOL_NAME


class PhraseFixParams(PersistedModel):
    """The tool's options on one Smart Notes field: which field it reads, what it writes.

    A :class:`~omnia.core.components.config.base.PersistedModel`: these live in a synced field
    chain, so an option a newer build adds must not turn the tool into an error here (ADR-010);
    a ``write`` this build does not know writes the corrected text.
    """

    source_field: str = Field(
        "",
        title=Text("Field to check", "Field cần kiểm tra"),
        description=Help(
            what=Text(
                "The field holding the sentence to check.",
                "Field chứa câu cần kiểm tra.",
            ),
            why=Text(
                "The field this tool sits on receives the fixed sentence.",
                "Field mà công cụ này nằm trên sẽ nhận câu đã sửa.",
            ),
        ),
    )
    write: str = Field(
        WRITE_CORRECTED,
        title=Text("What to write", "Ghi gì"),
        description=Help(
            what=Text(
                "The corrected text, or the corrected text with the changed words "
                "marked.",
                "Câu đã sửa, hoặc câu đã sửa có đánh dấu những từ đã đổi.",
            ),
            why=Text(
                "Marked words show at a glance what was wrong.",
                "Từ được đánh dấu cho thấy ngay chỗ sai.",
            ),
            details=Text(
                "A sentence with no mistakes is copied as it is.",
                "Câu không có lỗi được chép nguyên văn.",
            ),
        ),
        enum=list(WRITES),
        enum_labels=[WRITE_LABELS[value] for value in WRITES],
    )


class PhraseFixTool:
    """The "Phrase fix" tool Smart Notes runs, backed by Phrase Check's own checker.

    Args:
        correct: Checks one sentence (the plugin's ``correct``); raises with a sentence a
            person can act on.
        rules: Phrase Check's rules as stored now, read when asked (a rule saved in its pane
            pre-fills the next tool added without a restart).
    """

    name: ClassVar[str] = TOOL_NAME
    label: ClassVar[str] = Text("Phrase fix", "Sửa câu")
    description: ClassVar[str] = Text(
        "Check the sentence in the source field with Phrase Check and write the "
        "corrected "
        "sentence here. A sentence with no mistakes is copied as it is. One model "
        "call per "
        "note, on Phrase Check's own model.",
        "Kiểm tra câu trong field nguồn bằng Phrase Check và ghi câu đã sửa vào đây. "
        "Câu "
        "không có lỗi được chép nguyên văn. Mỗi note một lần gọi model, bằng model "
        "riêng của "
        "Phrase Check.",
    )
    kinds: ClassVar[frozenset[str]] = frozenset({"text"})
    # It spends a model call, so it is not "no AI cost"; but on Phrase Check's model, not the
    # row's Provider/Model, which Smart Notes then fades as unused.
    deterministic: ClassVar[bool] = False
    uses_provider: ClassVar[bool] = False
    required_params: ClassVar[frozenset[str]] = frozenset({"source_field"})
    params_model: ClassVar[type[PersistedModel]] = PhraseFixParams

    def __init__(
        self,
        correct: Callable[[str], Correction],
        rules: Callable[[], RuleBook],
    ) -> None:
        self._correct = correct
        self._rules = rules

    def run(self, fields: Mapping[str, str], params: Mapping[str, Any]) -> str:
        """The new HTML of the field this tool sits on, or ``""`` when there is nothing to fix.

        Args:
            fields: The note's fields as Smart Notes holds them now.
            params: The tool's params on this field.

        Raises:
            Exception: Whatever the checker raised (a provider failure, a sentence too long),
                with the sentence it was raised with.
        """
        source = str(params.get("source_field") or "").strip()
        key = field_key(fields, source) if source else None
        if key is None:
            return ""
        source_html = str(fields[key])
        sentence = strip_markup(source_html).strip()
        if not sentence:
            return ""
        return FixPolicy.written(
            self._correct(sentence),
            source_html,
            marked=params.get("write") == WRITE_MARKED,
        )

    @staticmethod
    def referenced_fields(params: Mapping[str, Any]) -> list[str]:
        """The field it reads: its source (never raises; ``params`` may be unvalidated)."""
        source = str(params.get("source_field") or "").strip()
        return [source] if source else []

    def prefill(self) -> dict[str, list[dict[str, Any]]]:
        """Each note type's rules as the tool's params, by the field each rule writes.

        ``{note type: [{"field": dest, "params": {"source_field", "write"}}]}``: adding the tool
        to a field a rule writes takes that rule's source and what it writes.
        """
        found: dict[str, list[dict[str, Any]]] = {}
        for rule in self._rules().rules():
            found.setdefault(rule.note_type, []).append(
                {
                    "field": rule.dest_field,
                    "params": {"source_field": rule.source_field, "write": rule.write},
                }
            )
        return found
