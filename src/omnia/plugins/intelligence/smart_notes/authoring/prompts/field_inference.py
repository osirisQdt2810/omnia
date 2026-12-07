"""Auto-smart: the model infers a type, a prompt and dependencies for each candidate field."""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.plugins.intelligence.smart_notes.authoring.models import (
    AutoSmartDep,
    AutoSmartField,
)
from omnia.plugins.intelligence.smart_notes.authoring.persona import first_json_object

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesFieldConfig,
        SmartNotesNoteTypeConfig,
    )

_VALID_TYPES = {"text", "image", "tts"}


class AutoSmartPrompt:
    """The auto-smart request: one structured message, and its JSON reply read back.

    Pure: no provider here. :class:`~omnia.plugins.intelligence.smart_notes.authoring.author.PromptAuthor`
    sends :meth:`message` and hands the reply to :meth:`parse`; :func:`apply_auto_smart` then
    writes the suggestions into a copy of the config.
    """

    def message(
        self,
        note_type: str,
        base_field: str,
        field_names: list[str],
        *,
        existing_deps: dict[str, list[AutoSmartDep]] | None = None,
    ) -> str:
        """Build the structured instruction asking the LLM for a type + prompt per field.

        Args:
            note_type: The note type's name (context for the model).
            base_field: The always-present input field (referenced as ``{{<base>}}``).
            field_names: The candidate field names (enabled, not locked, not the base field).
            existing_deps: The dependency edges already drawn for each field
                (``{field: [AutoSmartDep, ...]}``). When non-empty the model is told to KEEP these
                edges and only add missing ones; when empty/absent it proposes the graph fresh.

        Returns:
            A single prompt instructing the model to return a JSON object keyed by field name,
            each value ``{"type": "text|tts|image", "prompt": "<template>",
            "depends_on": [{"field": "<FieldName>", "kind": "hard|soft"}]}``.
        """
        fields_list = "\n".join(f"- {name}" for name in field_names)
        return (
            "You are a senior language master automating Anki flashcard creation for a learner "
            "who does not want to hand-write a prompt per field.\n\n"
            f'The note type is "{note_type}". Its base (input) field is "{base_field}"; '
            f"reference it in templates as {{{{{base_field}}}}}.\n\n"
            "For EACH target field below, infer from its name and the base field what it should "
            "contain, then choose:\n"
            '  - "type": one of "text", "tts", or "image". Use "tts" for audio/pronunciation '
            'fields, "image" for picture/illustration fields, and "text" otherwise '
            "(meaning, definition, example, IPA, translation, etc.).\n"
            '  - "prompt": a COMPLETE, production-grade generation template (not a one-liner) '
            f"that references {{{{{base_field}}}}} (and other fields by name where useful), "
            "self-guards when a referenced field may be empty, and pins down output to the "
            "standard in the system message FOR THE TYPE YOU CHOSE. In particular, for an "
            '"image" field write a DIRECT visual description of the picture to render (it is sent '
            "VERBATIM to an image model) — never an instruction to 'write an image prompt', never "
            "name DALL-E/Midjourney, and no 'output only text'/HTML.\n"
            '  - "depends_on": a list of the OTHER fields this field needs, each '
            '{"field": "<FieldName>", "kind": "hard"|"soft"}. A "hard" dependency means that '
            'field\'s content is required to generate this one; a "soft" dependency is helpful '
            "optional context. Only reference fields that exist (the base field or another target "
            "field), and NEVER create a cycle (no field may depend, directly or transitively, on "
            "itself).\n\n"
            f"Target fields:\n{fields_list}\n\n"
            f"{self._existing_deps_block(existing_deps)}"
            "Respond with ONLY a JSON object mapping each field name to "
            '{"type": ..., "prompt": ..., "depends_on": [...]}. No prose, no code fences.'
        )

    @staticmethod
    def _existing_deps_block(
        existing_deps: dict[str, list[AutoSmartDep]] | None,
    ) -> str:
        """Render the KEEP-these-edges block, or an empty string when no edges exist yet.

        Serializes the current dependency graph so the model respects user-drawn edges instead of
        clobbering them: it is told to keep every listed edge and only add the missing ones.
        """
        if not existing_deps:
            return ""
        lines: list[str] = []
        for field, deps in existing_deps.items():
            for dep in deps:
                lines.append(f'  - "{field}" depends on "{dep.field}" ({dep.kind})')
        if not lines:
            return ""
        listing = "\n".join(lines)
        return (
            "The dependency graph ALREADY has these edges — KEEP them exactly and only ADD any "
            f"missing dependencies (do not drop or change these):\n{listing}\n\n"
        )

    def parse(self, raw: str) -> dict[str, AutoSmartField]:
        """Parse the LLM reply into per-field suggestions, tolerating fences / extra prose.

        Extracts the first ``{...}`` JSON object from ``raw`` (so code fences or surrounding
        commentary don't break parsing), then reads each field's ``type``/``prompt``/``depends_on``.
        An invalid ``type`` falls back to ``"text"``; a missing ``prompt`` falls back to an empty
        string; ``depends_on`` is parsed defensively (see :meth:`_parse_deps`). No cycle validation
        happens here — the engine owns that.

        Args:
            raw: The model's raw text reply.

        Returns:
            A mapping of field name → :class:`AutoSmartField`.

        Raises:
            ProviderError: When no JSON object can be extracted or it is not an object.
        """
        data = first_json_object(raw)
        suggestions: dict[str, AutoSmartField] = {}
        for name, value in data.items():
            if not isinstance(value, dict):
                continue
            field_type = str(value.get("type", "text")).strip().lower()
            if field_type not in _VALID_TYPES:
                field_type = "text"
            prompt = str(value.get("prompt", "") or "")
            suggestions[str(name)] = AutoSmartField(
                type=field_type,
                prompt=prompt,
                depends_on=self._parse_deps(str(name), value.get("depends_on")),
            )
        return suggestions

    @staticmethod
    def _parse_deps(owner: str, value: object) -> tuple[AutoSmartDep, ...]:
        """Read one field's ``depends_on`` list into ``AutoSmartDep`` entries, tolerantly.

        Each entry needs a non-empty ``field`` (else it is dropped); ``kind`` defaults to ``"hard"``
        and anything other than ``"soft"`` becomes ``"hard"``; a self-reference (``owner`` naming
        itself) is ignored. A non-list ``value`` yields no edges.
        """
        if not isinstance(value, list):
            return ()
        deps: list[AutoSmartDep] = []
        for entry in value:
            if not isinstance(entry, dict):
                continue
            field = str(entry.get("field", "") or "").strip()
            if not field or field.lower() == owner.strip().lower():
                continue
            kind = (
                "soft"
                if str(entry.get("kind", "hard")).strip().lower() == "soft"
                else "hard"
            )
            deps.append(AutoSmartDep(field=field, kind=kind))
        return tuple(deps)


def apply_auto_smart(
    config: SmartNotesNoteTypeConfig, suggestions: dict[str, AutoSmartField]
) -> SmartNotesNoteTypeConfig:
    """Return ``config`` updated with the auto-smart ``suggestions``.

    ONLY enabled, non-locked fields get their ``type``/``prompt`` overwritten, and only when
    the model returned a suggestion for them. Locked fields, disabled fields, fields with no
    suggestion, and the base field are left untouched. The suggested ``depends_on`` fills the
    graph only where a field has NO explicit ``depends_on`` yet — user-drawn/existing edges are
    preserved (fill gaps, don't clobber) — AND only for deps the generated prompt actually
    references (``{{Field}}``). A suggested dep the prompt does not interpolate would be a
    dead edge (it orders/blocks but passes no value to the LLM), so it is dropped; every edge
    then reflects a real prompt reference.

    Args:
        config: The current note-type config.
        suggestions: Per-field suggestions from :meth:`AutoSmartPrompt.parse`.

    Returns:
        A new :class:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesNoteTypeConfig` (the input is not
        mutated).
    """
    from omnia.plugins.intelligence.smart_notes.config import FieldDep

    updated: list[SmartNotesFieldConfig] = []
    for field in config.fields:
        suggestion = suggestions.get(field.field)
        if (
            suggestion is not None
            and field.enabled
            and not field.prompt_locked
            and field.field != config.base_field
        ):
            change: dict[str, object] = {
                "type": suggestion.type,
                "prompt": suggestion.prompt,
            }
            # Fill the dependency graph only for a field that has no explicit edges yet (never
            # clobber user-drawn/existing ones) AND only for deps the generated prompt actually
            # references — a suggested dep the prompt doesn't interpolate would be a dead edge
            # (orders/blocks but passes no value), so drop it. Every kept edge maps to a {{ref}}.
            if not field.depends_on and suggestion.depends_on:
                from omnia.plugins.intelligence.smart_notes.engine.interpolation import (
                    extract_field_refs,
                )

                refs = {
                    ref.strip().lower() for ref in extract_field_refs(suggestion.prompt)
                }
                kept = [
                    FieldDep(field=dep.field, kind=dep.kind, auto=True)
                    for dep in suggestion.depends_on
                    if dep.field.strip().lower() in refs
                ]
                if kept:
                    change["depends_on"] = kept
            updated.append(field.copy(update=change))
        else:
            updated.append(field.copy())
    return config.copy(update={"fields": updated})


def candidate_fields(config: SmartNotesNoteTypeConfig) -> list[str]:
    """Return the field names auto-smart may rewrite: enabled, not locked, not the base."""
    return [
        field.field for field in config.generatable_fields() if not field.prompt_locked
    ]


def existing_deps(config: SmartNotesNoteTypeConfig) -> dict[str, list[AutoSmartDep]]:
    """The dependency edges already drawn per field, for seeding the auto-smart prompt.

    Only fields that actually carry explicit ``depends_on`` appear, so an empty graph yields an
    empty map (the model then proposes the graph fresh).
    """
    result: dict[str, list[AutoSmartDep]] = {}
    for field in config.fields:
        if field.depends_on:
            result[field.field] = [
                AutoSmartDep(field=dep.field, kind=dep.kind) for dep in field.depends_on
            ]
    return result
