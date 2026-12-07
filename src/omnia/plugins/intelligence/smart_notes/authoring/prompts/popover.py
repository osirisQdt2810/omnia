"""In-popover improve: a prompt's wording polished while its dependency set stays pinned."""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.plugins.intelligence.smart_notes.authoring.prompts.pinned import (
    PinnedRewritePrompt,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import FieldDep


class PopoverPrompt(PinnedRewritePrompt):
    """The pinned improve: better wording, exactly the same field references."""

    def message(
        self,
        note_type: str,
        base_field: str,
        target_field: str,
        prompt: str,
        fixed_deps: list[FieldDep],
    ) -> str:
        """Build the message improving a prompt's wording while PINNING its dependency set.

        The model may polish phrasing/guards/output rules but must reference EXACTLY the fields in
        ``fixed_deps`` — it may not add a new ``{{ref}}`` or drop an existing one.

        Args:
            note_type: The note type's name (context for the model).
            base_field: The always-present input field, referenced as ``{{<base>}}``.
            target_field: The field this prompt generates.
            prompt: The current prompt to polish.
            fixed_deps: The exact dependency set the rewrite must keep (no additions, no removals).

        Returns:
            A single user message instructing the pinned improvement (output is the prompt only).
        """
        return (
            f'Note type: "{note_type}". Base (input) field: {{{{{base_field}}}}}. '
            f'Field to generate: "{target_field}".\n\n'
            "Current prompt:\n"
            f'"""\n{prompt.strip()}\n"""\n\n'
            "Improve ONLY the wording — clarity, self-guards around empty fields, and Anki-friendly "
            "output rules. You MUST reference EXACTLY these fields and no others (do not add a new "
            f"field reference, do not drop one): {self.deps_listing(fixed_deps)}.\n\n"
            "Output ONLY the improved prompt text — no commentary, no quotes, no code fences."
        )
