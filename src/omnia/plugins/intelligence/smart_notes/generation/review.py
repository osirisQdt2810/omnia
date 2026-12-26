"""Review-time pre-generation for smart_notes (best-effort, current-card only).

The reference add-on keeps a generation buffer *ahead* of the reviewer by scanning the
scheduler's lookahead queue (``Scheduler.get_queued_cards``). That API is version-fragile on
the Anki 25.09 line, and a crash here would break the reviewer — which the task explicitly
forbids. So this implements the documented SIMPLER variant: when a card is shown, if it has
enabled smart-field rules whose target fields are still empty, generate just *that* card's
fields in the background and redraw it when done. No lookahead, no scheduler poking.

Gated by ``SmartNotesSettings.generate_at_review`` (default False). Every step is wrapped so a
failure logs and is swallowed rather than propagating into Anki's reviewer.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.pool import pooled_dispatch
from omnia.plugins.intelligence.smart_notes.engine import (
    GenerationResult,
    GenerationService,
    applies_to_deck,
)
from omnia.plugins.intelligence.smart_notes.generation.batch import (
    note_materializer,
)
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    GenerationStatus,
    StatusRecorder,
)
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    GeneratedNoteWriter,
    NoteLocks,
    note_fields,
    note_type_name,
)
from omnia.plugins.intelligence.smart_notes.generation.records.replaced_media import (
    ReplacedMedia,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesFieldRule,
        SmartNotesSettings,
    )

logger = get_logger("smart_notes")


class ReviewTimeEvaluator:
    """Generates the shown card's empty smart fields in the background, then redraws it."""

    def __init__(
        self,
        service: GenerationService,
        settings_provider: Callable[[], Optional[SmartNotesSettings]],
        locks: Optional[NoteLocks] = None,
    ) -> None:
        """Initialise the evaluator.

        Args:
            service: The plugin's generation service.
            settings_provider: Returns the current settings, or ``None`` with no collection.
            locks: The per-note locks, SHARED with the review-edit refresher when the plugin
                passes them in, so the two never generate the same note at once (the later
                write would silently discard the earlier one). ``None`` gives this evaluator
                locks of its own.
        """
        self._service = service
        # Settings are read FRESH each card (via the provider) so edits made mid-review apply.
        self._settings_provider = settings_provider
        # Note ids currently being generated, so a re-show of the same card mid-flight doesn't
        # kick off a duplicate background wave.
        self._locks = locks if locks is not None else NoteLocks()
        # The nid we last generated for during the CURRENT show. Writing the note redraws the
        # card, which re-fires ``reviewer_did_show_question`` for the SAME nid; if the target is
        # still empty (a provider returned empty text) that re-fire would regenerate forever.
        # This guard skips the redraw's re-fire; showing any other card overwrites it, so the
        # same card shown again later still re-evaluates.
        self._generated_for: Optional[int] = None

    def on_card_shown(
        self, card: Any, settings: Optional[SmartNotesSettings] = None
    ) -> None:
        """Hook callback for ``reviewer_did_show_question``: maybe pre-generate ``card``.

        Defensive by contract — any failure is logged and swallowed so the reviewer never
        crashes because of smart_notes. A no-op unless ``generate_at_review`` is enabled.

        Args:
            card: The card just shown.
            settings: Settings the caller already read for this show (the plugin reads them
                once for both review-time features); ``None`` reads them from the provider.
        """
        if settings is None:
            settings = self._settings_provider()
        if settings is None or not settings.generate_at_review or card is None:
            return
        try:
            self._maybe_generate(card, settings)
        except Exception:  # the reviewer must never crash because of this feature
            logger.exception("smart_notes: review-time generation failed")

    def _maybe_generate(self, card: Any, settings: SmartNotesSettings) -> None:
        nid = int(card.nid)
        if nid == self._generated_for:
            return  # this is the post-write redraw's re-fire for the same show — don't loop
        if nid in self._locks:
            return
        note = card.note()
        fields = note_fields(note)
        config = settings.note_type_config(note_type_name(note))
        if config is None or not applies_to_deck(config, int(card.did)):
            return
        # Only act when a generatable field meant for this note is still empty — else nothing
        # to fill (a row the note is not meant for stays empty by design).
        empty_targets = [
            f
            for f in config.fields_for_note(fields)
            if not str(fields.get(f.field, "")).strip()
        ]
        if not empty_targets or not self._locks.try_acquire(nid):
            return

        service = self._service
        writer = GeneratedNoteWriter(StatusRecorder.for_settings(settings))

        # One per note, shared with the write below: media written once, and the reference the
        # chain handed downstream is the one the note keeps.
        materialize_once = note_materializer(nid)

        def op() -> (
            tuple[list[tuple[SmartNotesFieldRule, GenerationResult]], GenerationStatus]
        ):
            # Review-time pre-generation only fills empty fields; blocked fields stay empty and
            # are not written (the next show re-evaluates), but they and the failed ones ride
            # along as the generation status of any write this run does make.
            # The card is already on screen, so the note's independent fields overlap here too;
            # the pool lives and dies inside op().
            with pooled_dispatch(settings.workers()) as dispatch:
                results, blocked, failed = service.generate_note(
                    config,
                    fields,
                    allow_empty_fields=settings.allow_empty_fields,
                    materialize=materialize_once,
                    note_id=nid,
                    dispatch=dispatch,
                )
            # The whole config ran, so this judges the whole note.
            return results, GenerationStatus.of(blocked, failed)

        try:
            anki_compat.run_in_background(
                op,
                on_success=lambda outcome: self._apply(
                    nid, outcome[0], materialize_once, writer, outcome[1]
                ),
                on_failure=lambda exc: self._on_failure(nid, exc),
            )
        except Exception:
            # Never scheduled, so neither callback will release the lock. The lock is shared
            # with the review-edit refresher, which would otherwise wait on this note forever.
            self._locks.release(nid)
            raise

    def _apply(
        self,
        nid: int,
        results: list[tuple[SmartNotesFieldRule, GenerationResult]],
        materialize_once: Callable[[SmartNotesFieldRule, GenerationResult], str],
        writer: GeneratedNoteWriter,
        status: GenerationStatus,
    ) -> None:
        self._locks.release(nid)
        # No content, no write — not even for the status. Any note write redraws the card the
        # user is looking at, and a tag is not worth that; the next content write carries it.
        if not results:
            return
        try:
            note = anki_compat.get_note(nid)
            applied = writer.apply(note, nid, results, materialize_once, status)
            if applied.written:
                anki_compat.update_note(note)
                # Mark BEFORE the redraw so the redraw's re-fire (same nid) is skipped.
                self._generated_for = nid
                anki_compat.redraw_reviewer_if_showing(nid)
                ReplacedMedia.trash(applied.superseded)
        except Exception:
            logger.exception("smart_notes: failed to write review-time note %s", nid)

    def _on_failure(self, nid: int, exc: Exception) -> None:
        self._locks.release(nid)
        logger.exception("smart_notes: review-time generation error: %s", exc)
