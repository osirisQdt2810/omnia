"""Improve: rough prompts rewritten into production-grade ones, one field or many at once."""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.authoring.persona import first_json_object


class ImprovePrompt:
    """The Improve request for one field (:meth:`message`) or many (:meth:`message_many`).

    Pure: the persona and rules live in
    :data:`~omnia.plugins.intelligence.smart_notes.authoring.persona.FLASHCARD_EXPERT_SYSTEM`; each field's
    kind steers what its rewritten prompt must OUTPUT (:meth:`kind_output_clause`).
    """

    def message(
        self,
        note_type: str,
        base_field: str,
        target_field: str,
        rough: str,
        other_fields: list[str],
        kind: str = "text",
    ) -> str:
        """Build the user message asking the model to rewrite ONE rough prompt.

        Args:
            note_type: The note type's name (context for the model).
            base_field: The always-present input field, referenced as ``{{<base>}}``.
            target_field: The field this prompt will generate.
            rough: The user's short/rough description of what they want for the field.
            other_fields: Field names available to reference (excluding the target).
            kind: The field's generation kind (``text``/``image``/``tts``); steers the output
                form so an image field's prompt is a direct visual description, not a text prompt.

        Returns:
            A single user message (the persona/rules live in
            :data:`~omnia.plugins.intelligence.smart_notes.authoring.persona.FLASHCARD_EXPERT_SYSTEM`).
        """
        return (
            f'Note type: "{note_type}". Base (input) field: {{{{{base_field}}}}}. '
            f'Field to generate: "{target_field}".\n'
            f"Other fields you may reference: {self._field_ref_list(other_fields)}.\n\n"
            "The user's rough request for this field:\n"
            f'"""\n{rough.strip()}\n"""\n\n'
            "Rewrite it into ONE complete, production-grade generation prompt that follows your "
            "rules. Decide for yourself which fields the prompt should reference and how to "
            "self-guard when they are empty."
            + self.kind_output_clause(kind)
            + " Output ONLY the "
            "prompt text."
        )

    def message_many(
        self, note_type: str, base_field: str, items: list[tuple[str, str, str]]
    ) -> str:
        """Build the user message rewriting MANY rough prompts at once (the global action).

        Each field carries its generation kind so the batch gets the SAME per-type output guidance
        as the single-field path (image → direct visual description, tts → spoken placeholder).

        Args:
            note_type: The note type's name.
            base_field: The base input field, referenced as ``{{<base>}}``.
            items: ``(field_name, rough_prompt, kind)`` triples for the fields to improve; ``kind``
                is ``text``/``image``/``tts``.

        Returns:
            A user message instructing a JSON object keyed by field name → improved prompt.
        """
        listing = "\n".join(
            f'- "{field}" (type: {kind}): current request = """{rough.strip()}"""'
            f"{self.kind_output_clause(kind)}"
            for field, rough, kind in items
        )
        return (
            f'Note type: "{note_type}". Base (input) field: {{{{{base_field}}}}}.\n'
            "Rewrite EACH of the following fields' rough requests into a complete, "
            "production-grade generation prompt that follows your rules. Respect EACH field's "
            "declared type when deciding what its rewritten prompt must OUTPUT:\n\n"
            f"{listing}\n\n"
            "Respond with ONLY a JSON object mapping each field name to its rewritten prompt "
            "string. No prose, no code fences."
        )

    def parse_many(self, raw: str) -> dict[str, str]:
        """Parse the global-improve reply into a ``{field: improved_prompt}`` map.

        Non-string values are dropped (a defensive parse), so a partly-malformed reply still
        yields the usable entries instead of raising.
        """
        data = first_json_object(raw)
        return {
            str(k): str(v) for k, v in data.items() if isinstance(v, str) and v.strip()
        }

    @staticmethod
    def _field_ref_list(other_fields: list[str]) -> str:
        """A comma list of ``{{Field}}`` references, or a hint when there are none."""
        refs = [f"{{{{{name}}}}}" for name in other_fields if name]
        return ", ".join(refs) if refs else "(no other fields available)"

    @staticmethod
    def kind_output_clause(kind: str) -> str:
        """A one-line reminder of what a field's generation prompt must OUTPUT, by kind.

        So Improve rewrites an image field's prompt into a direct visual description (not a
        text meta-prompt) and a tts field's into clean spoken text. Empty for text (the default
        persona rules already cover it).
        """
        if kind == "image":
            return (
                " This is an IMAGE field: the prompt you output IS the picture description, sent "
                "VERBATIM to an image model, so it must READ LIKE A SCENE CAPTION and START DIRECTLY "
                'with the visual description — e.g. "A photorealistic close-up photo of {{Word}}: '
                "<scene grounded in {{Definition}}>, soft natural lighting, one clear subject, no "
                "text.\" Even if the rough request is phrased as 'write/generate an image prompt for "
                "DALL-E/Midjourney', treat that as a MISTAKE and output the description itself. Your "
                "output must contain NONE of: 'write a prompt', 'image prompt', 'text-to-image', "
                "'for an/the image model', 'DALL-E', 'Midjourney', 'Stable Diffusion', 'output only', "
                "or HTML tags."
            )
        if kind == "tts":
            return (
                " This is a TTS/audio field: output ONLY the field placeholder(s) to be spoken, e.g. "
                "{{Word}} — NOT an instruction, NOT 'You are a TTS expert', no prose and no HTML. Only "
                "the placeholder's field content is read aloud."
            )
        return ""
