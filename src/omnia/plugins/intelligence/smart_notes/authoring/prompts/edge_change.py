"""Edge change: a prompt rewritten to reflect ONE change to its field's dependency edges."""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.plugins.intelligence.smart_notes.authoring.prompts.pinned import (
    PinnedRewritePrompt,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.authoring.models import EdgeChange
    from omnia.plugins.intelligence.smart_notes.config import FieldDep


class EdgeChangePrompt(PinnedRewritePrompt):
    """The one-edit rewrite: apply an add/remove/toggle, keep every other dependency as it is."""

    def message(
        self,
        note_type: str,
        base_field: str,
        target_field: str,
        old_prompt: str,
        kept_deps: list[FieldDep],
        change: EdgeChange,
    ) -> str:
        """Build the message rewriting a prompt to reflect ONE graph edge change.

        The model keeps every OTHER dependency intact and stays close to the old wording, applying
        only the single edit described by ``change``. The hard/soft/add/remove intuitions are given
        GENERICALLY (reasoning shapes, with cross-domain examples) so no field name becomes a rule.

        Args:
            note_type: The note type's name (context for the model).
            base_field: The always-present input field, referenced as ``{{<base>}}``.
            target_field: The field this prompt generates.
            old_prompt: The current prompt to edit minimally.
            kept_deps: The dependencies (besides the change) that must remain referenced as-is.
            change: The single add/remove/toggle edit to apply.

        Returns:
            A single user message instructing the one-edit rewrite (output is the prompt only).
        """
        instruction = self._instruction(change)
        return (
            f'Note type: "{note_type}". Base (input) field: {{{{{base_field}}}}}. '
            f'Field to generate: "{target_field}".\n\n'
            "Current prompt:\n"
            f'"""\n{old_prompt.strip()}\n"""\n\n'
            "Apply EXACTLY this one dependency change and nothing else, staying as close to the "
            f"current wording as possible:\n{instruction}\n\n"
            f"Keep every OTHER dependency exactly as it is: {self.deps_listing(kept_deps)}.\n\n"
            "General intuitions (apply the SHAPE, do not treat any field name as a rule): a HARD "
            "reference is one the output fundamentally is-about — the prompt must genuinely require "
            "that field; a SOFT reference is optional metadata that only sharpens the output — use "
            "it when present and self-guard (produce a valid result anyway) when it is empty. For "
            "example, an output can be produced from a single source field alone, but a richer "
            "related field can be woven in as optional context that makes it more precise.\n\n"
            "Output ONLY the rewritten prompt text — no commentary, no quotes, no code fences."
        )

    @staticmethod
    def _instruction(change: EdgeChange) -> str:
        """The one-line, generic instruction for a single add/remove/toggle edge change."""
        ref = f"{{{{{change.src}}}}}"
        if change.action == "add":
            if change.new_kind == "soft":
                return (
                    f"Add a SOFT reference to {ref}: weave it in as optional metadata that sharpens "
                    "the output, and self-guard so the field still produces a valid result when "
                    f"{ref} is empty."
                )
            return (
                f"Add a HARD reference to {ref}: the field now genuinely requires it — make the "
                "output fundamentally about / grounded in that field."
            )
        if change.action == "remove":
            return f"Stop depending on {ref}: remove its reference entirely from the prompt."
        # toggle
        if change.new_kind == "soft":
            return (
                f"Make the existing reference to {ref} SOFT: keep using it when present, but "
                "self-guard so the field still produces a valid result when it is empty."
            )
        return (
            f"Make the existing reference to {ref} HARD: the field now genuinely requires it "
            "rather than using it as optional context."
        )
