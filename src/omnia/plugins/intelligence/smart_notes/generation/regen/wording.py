"""Why a field was refused or skipped, in a sentence that names a cause the learner can act on.

English on purpose: the outcomes go back to a clipper through the loopback, and its replies
stay English (ADR-032).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from omnia.plugins.intelligence.smart_notes.engine.rules import (
    rule_source_fields,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    ALWAYS,
    may_overwrite,
)
from omnia.plugins.intelligence.smart_notes.generation.regen.outcome import (
    STATUS_BLOCKED,
    STATUS_ERROR,
    STATUS_NO_RULE,
    STATUS_NOT_GENERATABLE,
    STATUS_RULE_OFF,
    FieldOutcome,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesFieldConfig,
        SmartNotesFieldRule,
        SmartNotesNoteTypeConfig,
    )


def refusal(
    config: SmartNotesNoteTypeConfig,
    row: Optional[SmartNotesFieldConfig],
    name: str,
) -> FieldOutcome:
    """Explain why ``name`` is not a candidate, in the order the reasons exclude each other."""
    if name == config.base_field:
        return FieldOutcome(
            name,
            STATUS_NO_RULE,
            f"“{name}” is the input field these rules read — it is never generated.",
        )
    if row is None:
        return FieldOutcome(
            name, STATUS_NO_RULE, "No Smart Notes rule targets this field."
        )
    if not row.enabled:
        return FieldOutcome(
            name,
            STATUS_RULE_OFF,
            "Generate is unticked for this field — tick it in "
            "Tools → Omnia → Smart Notes.",
        )
    return FieldOutcome(
        name,
        STATUS_NOT_GENERATABLE,
        f"This version of Omnia cannot generate “{row.type}” fields — update Omnia.",
    )


def not_for_this_note(row: SmartNotesFieldConfig) -> FieldOutcome:
    """Refuse a row the note is not meant for: its ``applies_when`` field is empty here."""
    return FieldOutcome(
        row.field,
        STATUS_NO_RULE,
        f"This field is only made on notes whose “{row.applies_when}” is filled.",
    )


def skip_message(
    rule: Optional[SmartNotesFieldRule],
    fields: dict[str, str],
    outcomes: Optional[dict[str, FieldOutcome]] = None,
    *,
    overwrite_scope: str = ALWAYS,
) -> str:
    """Say why the engine skipped ``rule``, naming a cause the user can act on.

    A blank source is the usual reason, but not always the real one: a source this same run
    tried and could not produce is blank for a reason of its own, and telling the user to fill
    it — or to turn on "generate even when sources are empty", which would change nothing —
    points away from the actual failure. So a source that already has a verdict wins.

    The overwrite scope is checked FIRST of the two content reasons, because it is the one that
    explains a non-empty field. A field the scope protects has sources that are perfectly fine,
    so every later branch falls through to the catch-all and tells a user who just asked for a
    regeneration that there was nothing to generate — false, and pointing away from the single
    setting they can change.

    Args:
        rule: The compiled rule, or None when there is none.
        fields: The note's fields as they stood.
        outcomes: What the same run concluded about the other fields, if anything.
        overwrite_scope: Which existing content a regeneration may replace.
    """
    sources = rule_source_fields(rule) if rule is not None else []
    reported = outcomes or {}
    upstream = [
        name
        for name in sources
        if reported.get(name) is not None
        and reported[name].status in (STATUS_ERROR, STATUS_BLOCKED)
    ]
    if upstream:
        return f"Waiting on {join_names(upstream)}, which did not generate — fix that field first."
    if rule is not None and not may_overwrite(
        str(fields.get(rule.target_field, "")), overwrite_scope
    ):
        return (
            f"“{rule.target_field}” already holds content that “When overwriting, replace” is "
            "set to protect. Change that under Smart Notes → Options, or clear the field."
        )
    blank = [name for name in sources if not str(fields.get(name, "")).strip()]
    if not blank:
        return "Smart Notes found nothing to generate for this field."
    return (
        f"Nothing to work from: {join_names(blank)} {is_are(blank)} empty. Fill it, or turn "
        "on “Generate even when source fields are empty”."
    )


def join_names(names: list[str]) -> str:
    """Render field names for a sentence: ``“A”``, ``“A” and “B”``, ``“A”, “B” and “C”``."""
    quoted = [f"“{name}”" for name in names]
    if len(quoted) <= 1:
        return "".join(quoted)
    return ", ".join(quoted[:-1]) + " and " + quoted[-1]


def is_are(names: list[str]) -> str:
    """The verb that agrees with a :func:`join_names`-ed list of ``names``."""
    return "is" if len(names) == 1 else "are"
