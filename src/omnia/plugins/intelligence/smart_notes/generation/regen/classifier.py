"""Which requested fields a regeneration attempts, refuses, or would hold back (:class:`FieldClassifier`)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from omnia.plugins.intelligence.smart_notes.engine import (
    blocking_prerequisites,
    compile_note_type_rules,
    in_deck_scope,
)
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    smart_field_names,
)
from omnia.plugins.intelligence.smart_notes.generation.regen.note_access import (
    NoteSnapshot,
)
from omnia.plugins.intelligence.smart_notes.generation.regen.outcome import (
    STATUS_BLOCKED,
    STATUS_NO_RULE,
    FieldOutcome,
)
from omnia.plugins.intelligence.smart_notes.generation.regen.wording import (
    not_for_this_note,
    refusal,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesNoteTypeConfig,
    )


class FieldClassifier:
    """Splits a regeneration request into the fields it refuses and the ones it attempts.

    Shared by the run and by the preview (:meth:`RegenerationService.field_states`), so the two
    agree on which fields there are and which would be held back.
    """

    def classify(
        self,
        config: Optional[SmartNotesNoteTypeConfig],
        snapshot: NoteSnapshot,
        requested: Optional[list[str]],
    ) -> tuple[list[str], dict[str, FieldOutcome], list[str]]:
        """Split the request into what cannot be generated and what will be attempted.

        Returns ``(order, refusals, candidates)``: which field names to report on and in what
        order, the finished outcome of each one that will not be attempted, and the names that
        will.

        ``requested`` of ``None`` means "every field the NOTE has", which is the same list
        :meth:`RegenerationService.field_states` asks about — deliberately, because the two must agree. Deriving it
        from the CONFIG instead is how "one status per field, always" quietly stopped holding
        for a whole-note request: an unconfigured note type collapsed to no fields at all (so
        the run answered ``[]`` while the preview reported ``no_rule`` for every field, and the
        clipper had nothing to render and nothing to say), and ``generatable_fields()`` filtered
        out exactly the rows whose ``rule_off``/``not_generatable`` refusal is the one thing the
        user needed to read. A note-derived order can emit the whole vocabulary; a
        config-derived one cannot.
        """
        order = (
            requested if requested is not None else smart_field_names(snapshot.fields)
        )
        if config is None:
            return (
                order,
                {
                    name: FieldOutcome(
                        name,
                        STATUS_NO_RULE,
                        "This note type has no Smart Notes configuration.",
                    )
                    for name in order
                },
                [],
            )
        generatable = {row.field for row in config.generatable_fields()}
        rows = {row.field: row for row in config.fields}
        # Deck scope is a property of the whole config, not of one field, so it refuses every
        # candidate at once: the rules do not apply to the deck this note lives in.
        in_scope = in_deck_scope(config, snapshot.deck_ids)
        refusals: dict[str, FieldOutcome] = {}
        candidates: list[str] = []
        for name in order:
            if name not in snapshot.fields:
                # The request names a field this note does not have (a stale clipper UI, a
                # renamed field). Checked here rather than at the write, so it is reported
                # instead of costing a provider call whose result has nowhere to go.
                refusals[name] = FieldOutcome(
                    name, STATUS_NO_RULE, f"This note has no field named “{name}”."
                )
            elif name not in generatable:
                refusals[name] = refusal(config, rows.get(name), name)
            elif not in_scope:
                refusals[name] = FieldOutcome(
                    name,
                    STATUS_BLOCKED,
                    "This note's deck is outside the deck scope of its Smart Notes rules.",
                )
            elif not rows[name].applies_to(snapshot.fields):
                # Not this note's row: refused as "no rule" rather than handed to the run,
                # whose gate would drop it with nothing to say about why.
                refusals[name] = not_for_this_note(rows[name])
            else:
                candidates.append(name)
        # Deduplicated, because `candidates` becomes one RULE each and every rule is a provider
        # round trip on the user's paid key. A request naming one field fifty times would
        # otherwise buy fifty identical generations, and the body cap admits thousands of names.
        # `order` keeps its duplicates: it drives the reply, `outcomes` is keyed by name, so
        # every position the caller asked about still gets its answer.
        return order, refusals, list(dict.fromkeys(candidates))

    def predicted_blocks(
        self,
        config: Optional[SmartNotesNoteTypeConfig],
        snapshot: NoteSnapshot,
        candidates: list[str],
    ) -> set[str]:
        """Return the candidates the run would hold back, given what the note holds right now.

        Asks :func:`~omnia.plugins.intelligence.smart_notes.engine.blocking_prerequisites` — the RUN's own
        rule — rather than filtering prerequisites here. The two were separate copies of
        `kind == "hard"` and drifted the moment the run's rule changed, which is how a preview
        comes to disagree with the thing it is previewing.

        A prerequisite counts as met when the note already holds a non-blank value for it, or
        when it is itself one of the fields about to be attempted. That keeps this a subset of
        what a real run would block, which is the direction :meth:`RegenerationService.field_states` wants.
        """
        if config is None or not candidates:
            return set()
        wanted = set(candidates)
        present = {name.strip().lower() for name in wanted} | {
            name.strip().lower()
            for name, value in snapshot.fields.items()
            if str(value).strip()
        }
        return {
            rule.target_field
            for rule in compile_note_type_rules(config)
            if rule.target_field in wanted
            and any(
                field.strip().lower() not in present
                # The RUN's own rule, not a copy of it. This used to filter
                # `rule_prerequisites` on `kind == "hard"` inline, which was the run's rule
                # too — until the run's changed. A preview that disagrees with the run it is
                # previewing is worse than no preview: the clipper greyed a field out and told
                # the user it needed something, and pressing generate anyway produced it fine.
                for field in blocking_prerequisites(rule)
            )
        }
