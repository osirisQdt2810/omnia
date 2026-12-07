"""Dependency kinds: the model labels each field a prompt references as a hard or soft need."""

from __future__ import annotations

import json
import re

from omnia.plugins.intelligence.smart_notes.authoring.models import EdgeKinding
from omnia.plugins.intelligence.smart_notes.authoring.persona import first_json_object


class DependencyKindsPrompt:
    """The hard/soft classification request, for one field or many in one call.

    Pure: the rubric lives in
    :data:`~omnia.plugins.intelligence.smart_notes.authoring.persona.DEPENDENCY_CLASSIFIER_SYSTEM`. Both
    replies are read with the same per-entry tolerance (:meth:`_parse_kindings`).
    """

    def message(
        self,
        note_type: str,
        base_field: str,
        target_field: str,
        prompt: str,
        refs: list[str],
    ) -> str:
        """Build the message asking the model to label each referenced field hard/soft.

        Generic across note types: it names the note type, the base field, the field being
        generated, the prompt under inspection, and the referenced fields to classify, but bakes no
        note-specific rule into the wording (the hard/soft rubric lives in
        :data:`~omnia.plugins.intelligence.smart_notes.authoring.persona.DEPENDENCY_CLASSIFIER_SYSTEM`).

        Args:
            note_type: The note type's name (context for the model).
            base_field: The always-present input field, referenced as ``{{<base>}}``.
            target_field: The field this prompt generates.
            prompt: The prompt template whose references are being classified.
            refs: The referenced field names to classify (each labelled exactly once).

        Returns:
            A single user message asking for ``{"dependencies": [{"field", "kind", "reason"}]}``.
        """
        refs_list = "\n".join(f"- {name}" for name in refs)
        return (
            f'Note type: "{note_type}". Base (input) field: {{{{{base_field}}}}}. '
            f'Field being generated: "{target_field}".\n\n'
            "This field's generation prompt is:\n"
            f'"""\n{prompt.strip()}\n"""\n\n'
            "Classify how the generated field depends on EACH of these referenced fields "
            "(hard = its content fundamentally is-about / cannot exist without the reference; "
            "soft = the reference only sharpens an output already producible without it):\n"
            f"{refs_list}\n\n"
            'Respond with ONLY {"dependencies": [{"field": "<name>", "kind": "hard"|"soft", '
            '"reason": "<short>"}]}. No prose, no code fences.'
        )

    def parse(self, raw: str) -> tuple[EdgeKinding, ...]:
        """Parse the classifier reply into per-ref hard/soft verdicts, tolerantly.

        Accepts either the ``{"dependencies": [...]}`` wrapper or a bare JSON array of entries.
        Mirrors auto-smart's defensive style: an entry needs a non-empty ``field`` (else
        dropped); ``kind`` defaults to ``"hard"`` and anything other than ``"soft"`` becomes
        ``"hard"``; entries are de-duplicated case-insensitively (first wins). Self-references
        cannot be excluded here (no owner is known) — the caller passes only cross-field refs.

        Args:
            raw: The model's raw text reply.

        Returns:
            One :class:`EdgeKinding` per distinct referenced field.

        Raises:
            ProviderError: When no JSON object/array can be extracted from ``raw``.
        """
        return self._parse_kindings(self._classified_entries(raw))

    def message_batch(
        self,
        note_type: str,
        base_field: str,
        items: list[tuple[str, str, list[str]]],
    ) -> str:
        """Build ONE message asking the model to classify many fields' refs in a single call.

        The cost mitigation for big note types (a note with dozens of fields must not fan out to one
        LLM call per field on Auto-prompt / Improve-all). Generic across note types — it bakes no
        note-specific rule into the wording (the hard/soft rubric lives in
        :data:`~omnia.plugins.intelligence.smart_notes.authoring.persona.DEPENDENCY_CLASSIFIER_SYSTEM`).

        Args:
            note_type: The note type's name (context for the model).
            base_field: The always-present input field, referenced as ``{{<base>}}``.
            items: ``(target_field, prompt, refs)`` triples — one per field to classify. ``refs`` is
                the referenced field names that field's prompt needs labelled.

        Returns:
            A single user message asking for a JSON object mapping each target field to its list of
            ``{"field", "kind"}`` verdicts.
        """
        blocks: list[str] = []
        for target_field, prompt, refs in items:
            refs_list = "\n".join(f"    - {name}" for name in refs)
            blocks.append(
                f'- Field "{target_field}", generation prompt:\n'
                f'  """\n{prompt.strip()}\n"""\n'
                f"  Referenced fields to classify:\n{refs_list}"
            )
        listing = "\n\n".join(blocks)
        return (
            f'Note type: "{note_type}". Base (input) field: {{{{{base_field}}}}}.\n\n'
            "For EACH field below, classify how the generated field depends on EACH of its "
            "referenced fields (hard = its content fundamentally is-about / cannot exist without "
            "the reference; soft = the reference only sharpens an output already producible without "
            f"it):\n\n{listing}\n\n"
            "Respond with ONLY a JSON object mapping each field name to its verdicts: "
            '{"<FieldName>": [{"field": "<name>", "kind": "hard"|"soft"}, ...], ...}. '
            "No prose, no code fences."
        )

    def parse_batch(self, raw: str) -> dict[str, tuple[EdgeKinding, ...]]:
        """Parse the batch classifier reply into ``{field: (EdgeKinding, ...)}``, tolerantly.

        Reuses the single-reply per-entry tolerance (:meth:`parse`'s rules) for each
        field's verdict list: an entry needs a non-empty ``field`` (else dropped); ``kind`` defaults
        to ``"hard"`` and anything other than ``"soft"`` becomes ``"hard"``; entries are
        de-duplicated case-insensitively (first wins). A map entry whose value is not a list is
        dropped, and a field key that strips to empty is dropped.

        Args:
            raw: The model's raw text reply.

        Returns:
            A mapping of target field name → its classified ``EdgeKinding`` tuple.

        Raises:
            ProviderError: When no JSON object can be extracted or it is not an object.
        """
        data = first_json_object(raw)
        result: dict[str, tuple[EdgeKinding, ...]] = {}
        for name, value in data.items():
            field = str(name).strip()
            if not field or not isinstance(value, list):
                continue
            result[field] = self._parse_kindings(value)
        return result

    @staticmethod
    def _parse_kindings(entries: list[object]) -> tuple[EdgeKinding, ...]:
        """Read one field's verdict list into de-duplicated ``EdgeKinding`` entries, tolerantly.

        The shared per-entry parse for both the single (:meth:`parse`) and the batch (:meth:`parse_batch`) classifier replies.
        """
        kindings: list[EdgeKinding] = []
        seen: set[str] = set()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            field = str(entry.get("field", "") or "").strip()
            lower = field.lower()
            if not field or lower in seen:
                continue
            seen.add(lower)
            kind = (
                "soft"
                if str(entry.get("kind", "hard")).strip().lower() == "soft"
                else "hard"
            )
            reason = str(entry.get("reason", "") or "").strip()
            kindings.append(EdgeKinding(field=field, kind=kind, reason=reason))
        return tuple(kindings)

    @staticmethod
    def _classified_entries(raw: str) -> list[object]:
        """Read the classifier reply's entry list from the wrapper key or a bare array.

        The shared :func:`first_json_object` extractor only yields ``{...}`` objects, so a bare
        ``[...]`` array reply is parsed here directly (with the same fence/prose tolerance) before
        falling back to the ``"dependencies"`` wrapper key.
        """
        array_match = re.search(r"\[.*\]", raw or "", re.DOTALL)
        object_match = re.search(r"\{.*\}", raw or "", re.DOTALL)
        # Prefer a bare array only when it is not merely the wrapper object's inner list.
        if array_match and (
            object_match is None or array_match.start() < object_match.start()
        ):
            try:
                data = json.loads(array_match.group(0))
            except json.JSONDecodeError:
                data = None
            if isinstance(data, list):
                return list(data)
        wrapper = first_json_object(raw)
        deps = wrapper.get("dependencies")
        return list(deps) if isinstance(deps, list) else []
