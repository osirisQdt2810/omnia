"""Prompt authoring: infer field prompts/types (auto-smart) and refine rough prompts.

Users either let the LLM infer a generation prompt + type per field ("auto-smart") or type a
short, rough description that the LLM rewrites into a polished, self-guarding, Anki-optimised
prompt ("improve"). The message-building and reply-parsing are PURE, one class per task in
``authoring/prompts``; :class:`PromptAuthor` is the object that wraps an injected
``LLMProvider`` (DIP) and turns those pure pieces into the authoring actions. This module imports
nothing from ``aqt``/``anki``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia import envs
from omnia.plugins.intelligence.smart_notes.authoring.models import (
    EdgeChange,
    EdgeKinding,
    PromptRewrite,
)
from omnia.plugins.intelligence.smart_notes.authoring.persona import (
    DEPENDENCY_CLASSIFIER_SYSTEM,
    FLASHCARD_EXPERT_SYSTEM,
)
from omnia.plugins.intelligence.smart_notes.authoring.prompts import (
    AutoSmartPrompt,
    DependencyKindsPrompt,
    EdgeChangePrompt,
    ImprovePrompt,
    PinnedRewritePrompt,
    PopoverPrompt,
    apply_auto_smart,
    candidate_fields,
    existing_deps,
)
from omnia.plugins.intelligence.smart_notes.engine.dependencies.consistency import (
    NodeEdgeSet,
)

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.llm.contract import LLMProvider
    from omnia.plugins.intelligence.smart_notes.config import (
        FieldDep,
        SmartNotesNoteTypeConfig,
    )


class PromptAuthor:
    """Authors/refines field-generation prompts via an injected LLMProvider (DIP).

    Composes the pure prompt classes (``authoring/prompts``) so the authoring actions — infer prompts for a
    whole note type (:meth:`auto_smart`), rewrite one rough prompt (:meth:`improve`), and
    rewrite many at once (:meth:`improve_all`) — share one LLM and one persona. Provider or
    parse failures raise :class:`~omnia.core.intelligence.providers.errors.ProviderError`.
    """

    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm
        self._auto_smart = AutoSmartPrompt()
        self._improve = ImprovePrompt()
        self._kinds = DependencyKindsPrompt()
        self._edge_change = EdgeChangePrompt()
        self._popover = PopoverPrompt()

    def auto_smart(self, config: SmartNotesNoteTypeConfig) -> SmartNotesNoteTypeConfig:
        """Infer prompts/types for ``config``'s candidate fields, then apply them.

        Gathers the candidate fields (enabled, not locked, not the base), builds the structured
        prompt, calls the LLM, parses the JSON reply, and applies it to a copy of ``config``. A
        no-op (returns ``config`` unchanged) when there are no candidate fields.

        Raises:
            ProviderError: On a provider failure or an unparseable reply.
        """
        candidates = candidate_fields(config)
        if not candidates:
            return config
        prompt = self._auto_smart.message(
            config.note_type,
            config.base_field,
            candidates,
            existing_deps=existing_deps(config),
        )
        raw = self._llm.generate_text(
            prompt,
            system=FLASHCARD_EXPERT_SYSTEM,
            temperature=envs.OMNIA_SMART_NOTES_AUTO_PROMPT_TEMPERATURE,
        )
        return apply_auto_smart(config, self._auto_smart.parse(raw))

    def improve(
        self,
        *,
        note_type: str,
        base_field: str,
        target_field: str,
        rough: str,
        other_fields: list[str],
        kind: str = "text",
    ) -> str:
        """Rewrite one field's rough prompt into a polished one (best result text).

        Returns the original ``rough`` text unchanged when it is blank (nothing to improve).
        ``kind`` (``text``/``image``/``tts``) steers the output form so an image field's
        prompt becomes a direct visual description, not a text meta-prompt.

        Raises:
            ProviderError: On a provider/network failure.
        """
        if not rough.strip():
            return rough
        message = self._improve.message(
            note_type, base_field, target_field, rough, other_fields, kind
        )
        out = self._llm.generate_text(
            message,
            system=FLASHCARD_EXPERT_SYSTEM,
            temperature=envs.OMNIA_SMART_NOTES_IMPROVE_PROMPT_TEMPERATURE,
        )
        return out.strip() or rough

    def improve_all(
        self,
        *,
        note_type: str,
        base_field: str,
        items: list[tuple[str, str, str]],
    ) -> dict[str, str]:
        """Rewrite many fields' rough prompts at once; return ``{field: improved_prompt}``.

        A no-op (returns ``{}``) when there are no items with a non-blank prompt. Each item's
        ``kind`` (``text``/``image``/``tts``) is threaded through so the batch gets the same
        per-type output guidance as :meth:`improve`.

        Raises:
            ProviderError: On a provider/network failure or an unparseable reply.
        """
        pending = [
            (field, rough, kind) for field, rough, kind in items if rough.strip()
        ]
        if not pending:
            return {}
        message = self._improve.message_many(note_type, base_field, pending)
        raw = self._llm.generate_text(
            message,
            system=FLASHCARD_EXPERT_SYSTEM,
            temperature=envs.OMNIA_SMART_NOTES_IMPROVE_ALL_TEMPERATURE,
        )
        return self._improve.parse_many(raw)

    # -- two-way sync ------------------------------------------------------

    def classify_dependencies(
        self,
        *,
        note_type: str,
        base_field: str,
        target_field: str,
        prompt: str,
        refs: list[str],
    ) -> tuple[EdgeKinding, ...]:
        """Label each of ``refs`` as a hard or soft dependency of ``target_field``.

        Returns ``()`` immediately — WITHOUT calling the LLM — when ``refs`` is empty (nothing
        to classify). Otherwise builds the classifier message, calls the model at the
        deterministic classify temperature, and parses the reply.

        Raises:
            ProviderError: On a provider failure or an unparseable reply.
        """
        if not refs:
            return ()
        message = self._kinds.message(note_type, base_field, target_field, prompt, refs)
        raw = self._llm.generate_text(
            message,
            system=DEPENDENCY_CLASSIFIER_SYSTEM,
            temperature=envs.OMNIA_SMART_NOTES_CLASSIFY_DEPS_TEMPERATURE,
        )
        return self._kinds.parse(raw)

    def classify_dependencies_batch(
        self,
        *,
        note_type: str,
        base_field: str,
        items: list[tuple[str, str, list[str]]],
    ) -> dict[str, tuple[EdgeKinding, ...]]:
        """Classify many fields' refs hard/soft in ONE LLM call (cost mitigation).

        The batched counterpart of :meth:`classify_dependencies`: a big note type (dozens of
        fields) would otherwise fan out to one LLM call per field on Auto-prompt / Improve-all.
        Returns ``{}`` immediately — WITHOUT calling the LLM — when EVERY item has empty refs
        (nothing to classify). Items whose refs are empty are dropped from the request (the model
        is only asked about fields that actually reference something); the caller reconciles those
        empty-ref fields itself (to drop a vanished derived edge), no model needed. Uses the
        deterministic classify temperature.

        Args:
            note_type: The note type's name (context for the model).
            base_field: The always-present input field, referenced as ``{{<base>}}``.
            items: ``(target_field, prompt, refs)`` triples. ``refs`` should be the field names
                needing classification (typically the NEW refs); passing all refs is harmless —
                the reconciler keeps existing kinds regardless.

        Returns:
            A mapping of target field name → its classified ``EdgeKinding`` tuple. Fields whose
            refs were empty are absent.

        Raises:
            ProviderError: On a provider failure or an unparseable reply.
        """
        pending = [
            (target_field, prompt, refs) for target_field, prompt, refs in items if refs
        ]
        if not pending:
            return {}
        message = self._kinds.message_batch(note_type, base_field, pending)
        raw = self._llm.generate_text(
            message,
            system=DEPENDENCY_CLASSIFIER_SYSTEM,
            temperature=envs.OMNIA_SMART_NOTES_CLASSIFY_DEPS_TEMPERATURE,
        )
        return self._kinds.parse_batch(raw)

    def rewrite_for_edge_change(
        self,
        *,
        note_type: str,
        base_field: str,
        target_field: str,
        old_prompt: str,
        kept_deps: list[FieldDep],
        change: EdgeChange,
        known_fields: list[str],
        intended_depends_on: list[FieldDep],
    ) -> PromptRewrite:
        """Rewrite a prompt to reflect ONE graph edge change, guarded at the Python boundary.

        Asks the model to apply ``change`` (keeping ``kept_deps``), then VERIFIES the rewrite
        derives the INTENDED dependency edge set before accepting it. The intended set is derived
        from ``intended_depends_on`` (which already carries the change's kind — e.g. a soft add
        carries the soft kind), so a soft edge is validated against soft and does not falsely
        fail just because a bare derived ref defaults to hard. On a mismatch / bad syntax it does
        ONE bounded repair retry; if still inconsistent it returns the unchanged ``old_prompt``
        with ``ok=False``.

        Raises:
            ProviderError: On a provider/network failure.
        """
        message = self._edge_change.message(
            note_type, base_field, target_field, old_prompt, kept_deps, change
        )
        return self._guarded_rewrite(
            message=message,
            old_prompt=old_prompt,
            target_field=target_field,
            intended_depends_on=intended_depends_on,
            known_fields=known_fields,
            temperature=envs.OMNIA_SMART_NOTES_REWRITE_EDGE_TEMPERATURE,
        )

    def improve_in_popover(
        self,
        *,
        note_type: str,
        base_field: str,
        target_field: str,
        prompt: str,
        fixed_deps: list[FieldDep],
        known_fields: list[str],
    ) -> PromptRewrite:
        """Improve a prompt's wording while PINNING its dependency set, guarded at the boundary.

        Same consistency gate as :meth:`rewrite_for_edge_change`, but the intended edge set is
        ``fixed_deps`` itself: a rewrite that adds or drops a field reference fails the gate and
        the unchanged ``prompt`` is returned with ``ok=False``. Reuses the existing improve
        temperature (``OMNIA_SMART_NOTES_IMPROVE_PROMPT_TEMPERATURE``) — the in-popover improve
        is the same single-prompt polish task, just with a pinned dependency set.

        Raises:
            ProviderError: On a provider/network failure.
        """
        message = self._popover.message(
            note_type, base_field, target_field, prompt, fixed_deps
        )
        return self._guarded_rewrite(
            message=message,
            old_prompt=prompt,
            target_field=target_field,
            intended_depends_on=fixed_deps,
            known_fields=known_fields,
            temperature=envs.OMNIA_SMART_NOTES_IMPROVE_PROMPT_TEMPERATURE,
        )

    def _guarded_rewrite(
        self,
        *,
        message: str,
        old_prompt: str,
        target_field: str,
        intended_depends_on: list[FieldDep],
        known_fields: list[str],
        temperature: float,
    ) -> PromptRewrite:
        """Run a rewrite request through the consistency gate with one bounded repair retry.

        The INTENDED edge set is derived ONCE from a synthetic prompt that references every field
        in ``intended_depends_on`` (so the full intended REF set is captured) UNIONed with
        ``intended_depends_on`` itself (so each edge carries its intended kind — a soft add is
        validated against soft). Each candidate prompt is then derived FROM ITS OWN ``{{refs}}``
        ONLY (no explicit deps) and diffed against the intended set: the gate passes when no ref
        was added or removed and the candidate's braces are well-formed. A KIND difference does
        NOT fail the gate
        (:class:`~omnia.plugins.intelligence.smart_notes.engine.dependencies.consistency.ConsistencyResult`
        leaves ``ok`` True on a kind change), which is exactly why a soft add — whose prompt ref
        derives a default-hard edge — does not falsely fail. A first failure re-asks the model
        once with the violation appended; a second failure returns ``old_prompt`` with
        ``ok=False``.
        """
        intended = NodeEdgeSet.derive(
            target_field,
            PinnedRewritePrompt.synthetic_prompt(intended_depends_on),
            intended_depends_on,
            known_fields,
        )
        retry_message = message
        last_messages: tuple[str, ...] = ()
        for attempt in range(2):
            candidate = self._llm.generate_text(
                retry_message,
                system=FLASHCARD_EXPERT_SYSTEM,
                temperature=temperature,
            ).strip()
            after = NodeEdgeSet.derive(target_field, candidate, [], known_fields)
            result = intended.diff(after)
            if result.ok:
                return PromptRewrite(prompt=candidate, ok=True)
            last_messages = result.messages
            if attempt == 0:
                retry_message = (
                    f"{message}\n\nYour previous rewrite was rejected because it changed the "
                    "dependency set. Fix EXACTLY these issues and reference precisely the "
                    f"intended fields: {'; '.join(result.messages) or 'inconsistent references'}."
                )
        return PromptRewrite(
            prompt=old_prompt,
            ok=False,
            old_prompt=old_prompt,
            reason="; ".join(last_messages)
            or "rewrite did not match the intended dependencies",
        )
