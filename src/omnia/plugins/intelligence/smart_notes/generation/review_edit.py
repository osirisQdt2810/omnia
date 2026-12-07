"""Refresh a note's derived smart fields after the user edits a field while reviewing.

Fixing a typo in ``Example 1`` during review left ``Example 1 (vi)``, its audio and its cloze
describing the sentence as it was. This module notices the edit and remakes what depends on it,
through the SAME regeneration path the clippers use
(:meth:`~omnia.plugins.intelligence.smart_notes.generation.regen.RegenerationService.refresh`) —
no second generation path, no patching of the Reviewer.

The flow, and why each step sits where it does:

1. **Snapshot when the question is shown** (``reviewer_did_show_question``). A redraw of the
   SAME card — after the Edit window saves, after review pre-generation writes, after a refresh
   of a sibling — keeps the first snapshot, because re-snapshotting would swallow the very edit
   that caused the redraw.
2. **Diff after the answer lands** (``reviewer_did_answer_card``, which Anki fires once the
   answer operation succeeded). Answering is the user saying "done with this card", so no
   refresh ever starts while they are still typing. The check waits :data:`_SETTLE_MS` first:
   Edit Field During Review saves on BLUR, and that save can land just after the answer.
3. **Regenerate the stale closure in the background**
   (:meth:`~omnia.plugins.intelligence.smart_notes.engine.dependencies.staleness.FieldEdit.stale_fields`), one
   run per note at a time; edits arriving meanwhile are merged into ONE follow-up run. When the
   refreshed note is the one on screen (a sibling card is up by then), the reviewer is redrawn
   so it stops drawing — and editing from — its cached copy of the old fields.

Leaving the reviewer (``reviewer_will_end``) drops the snapshot: a card that was never answered
is never refreshed. Every callback is guarded — the reviewer must never crash because of this.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.engine import (
    compile_note_type_rules,
    in_deck_scope,
)
from omnia.plugins.intelligence.smart_notes.engine.dependencies.staleness import (
    FieldEdit,
)
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    NoteLocks,
    note_fields,
    note_type_name,
)
from omnia.plugins.intelligence.smart_notes.generation.regen import (
    STATUS_ERROR,
    STATUS_GENERATED,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings
    from omnia.plugins.intelligence.smart_notes.generation.regen import (
        FieldOutcome,
        RegenerationService,
    )

logger = get_logger("smart_notes")

# Lets a blur-triggered save (Edit Field During Review) land before the note is re-read. That
# add-on saves when the field loses focus, and pressing an answer key is what takes the focus.
_SETTLE_MS = 400
# How long to wait before trying again when the note is already being generated (by an
# earlier refresh, or by review pre-generation). Re-armed until the note is free, with at most
# one timer armed per note.
_RETRY_MS = 1000


@dataclass(frozen=True)
class _Shown:
    """The note as it stood when its card's question was shown."""

    card_id: int
    note_id: int
    note_type: str
    fields: dict[str, str]


class ReviewEditRefresher:
    """Remakes the fields that depend on a field the user edited during review."""

    def __init__(
        self,
        regen: RegenerationService,
        settings_provider: Callable[[], Optional[SmartNotesSettings]],
        locks: NoteLocks,
    ) -> None:
        """Initialise the refresher.

        Args:
            regen: The plugin's regeneration service; :meth:`refresh` is the one call used.
            settings_provider: Returns the CURRENT settings (or ``None``), read fresh on every
                callback so a toggle flipped mid-review applies to the next card.
            locks: The per-note locks, shared with the review-time evaluator so the two never
                write the same note concurrently.
        """
        self._regen = regen
        self._settings_provider = settings_provider
        self._locks = locks
        self._shown: Optional[_Shown] = None
        # Edits detected but not yet handed to a run, keyed by note id, with the note type the
        # stale closure must be recomputed against when the run finally starts.
        self._pending: dict[int, tuple[str, FieldEdit]] = {}
        self._retry_armed: set[int] = set()
        self._closed = False

    # --- hook callbacks ----------------------------------------------------------------------
    def on_question_shown(
        self, card: Any, settings: Optional[SmartNotesSettings] = None
    ) -> None:
        """``reviewer_did_show_question``: snapshot the card's note (once per show).

        Args:
            card: The card just shown.
            settings: Settings the caller already read for this show (the plugin reads them
                once for both review-time features); ``None`` reads them from the provider.
        """
        self._safely("snapshot", lambda: self._snapshot(card, settings))

    def on_card_answered(self, reviewer: Any, card: Any, ease: int) -> None:
        """``reviewer_did_answer_card``: check the shown card's note for edits, after a settle."""
        self._safely("answer", lambda: self._answered(card))

    def on_review_end(self) -> None:
        """``reviewer_will_end``: forget the snapshot; an unanswered card is not refreshed."""
        self._shown = None

    def teardown(self) -> None:
        """Disarm everything, so a timer or run armed before disable does nothing after it."""
        self._closed = True
        self._shown = None
        self._pending.clear()
        self._retry_armed.clear()

    # --- detection ---------------------------------------------------------------------------
    def _snapshot(self, card: Any, given: Optional[SmartNotesSettings]) -> None:
        settings = self._enabled_settings(given)
        if settings is None or card is None:
            return
        card_id = int(card.id)
        if self._shown is not None and self._shown.card_id == card_id:
            return  # a redraw of the same card: keep the snapshot, or the edit is swallowed
        self._shown = None
        note = card.note()
        note_type = note_type_name(note)
        if settings.note_type_config(note_type) is None:
            return
        self._shown = _Shown(card_id, int(card.nid), note_type, note_fields(note))

    def _answered(self, card: Any) -> None:
        shown = self._shown
        if shown is None or card is None or shown.card_id != int(card.id):
            return
        # Cleared NOW, not when the check runs: the next card's question is shown before the
        # settle delay is over, and its snapshot must not be mistaken for this one.
        self._shown = None
        anki_compat.single_shot(_SETTLE_MS, self._timer(lambda: self._check(shown)))

    def _check(self, shown: _Shown) -> None:
        """Diff ``shown`` against the note as it is now and queue the stale fields (main thread)."""
        settings = self._enabled_settings()
        if settings is None:
            return
        note = anki_compat.get_note_or_none(shown.note_id)
        if note is None or note_type_name(note) != shown.note_type:
            logger.debug(
                "smart_notes: note %s is gone or changed type; no refresh",
                shown.note_id,
            )
            return
        config = settings.note_type_config(shown.note_type)
        # The same deck-scope predicate the run applies (RegenerationService._classify),
        # checked here so an out-of-scope note costs nothing at all.
        if config is None or not in_deck_scope(config, anki_compat.note_deck_ids(note)):
            return
        after = note_fields(note)
        edit = FieldEdit.between(shown.note_id, shown.fields, after)
        if not edit:
            return
        if not edit.stale_fields(compile_note_type_rules(config)):
            logger.debug(
                "smart_notes: edit of %s on note %s has no enabled dependents",
                sorted(edit.fields),
                shown.note_id,
            )
            return
        self._rebase(shown.note_id, after)
        queued = self._pending.get(shown.note_id)
        merged = queued[1].merged(edit) if queued is not None else edit
        self._pending[shown.note_id] = (shown.note_type, merged)
        self._start(shown.note_id)

    def _rebase(self, note_id: int, after: dict[str, str]) -> None:
        """Move a sibling card's live snapshot onto the note as just read.

        The sibling may have been snapshotted before the blur-save landed; left alone, its own
        answer would see the same edit again and pay for the same refresh twice.
        """
        if self._shown is not None and self._shown.note_id == note_id:
            self._shown = _Shown(
                self._shown.card_id, note_id, self._shown.note_type, dict(after)
            )

    # --- running -----------------------------------------------------------------------------
    def _start(self, note_id: int) -> None:
        """Hand the note's pending edit to a background refresh, unless one is already running."""
        if self._closed:
            return
        if note_id in self._locks:
            if note_id not in self._retry_armed:
                self._retry_armed.add(note_id)
                anki_compat.single_shot(
                    _RETRY_MS, self._timer(lambda: self._retry(note_id))
                )
            return
        queued = self._pending.pop(note_id, None)
        settings = self._enabled_settings()
        if queued is None or settings is None:
            return
        note_type, edit = queued
        config = settings.note_type_config(note_type)
        # Recomputed against the settings as they are NOW: a row may have been switched off
        # while this edit waited for the note to come free.
        stale = edit.stale_fields(compile_note_type_rules(config)) if config else []
        if not stale or not self._locks.try_acquire(note_id):
            return
        regen = self._regen
        try:
            anki_compat.run_in_background(
                lambda: regen.refresh(note_id, stale),
                on_success=lambda outcomes: self._safely(
                    "result", lambda: self._on_done(note_id, outcomes)
                ),
                on_failure=lambda exc: self._safely(
                    "failure", lambda: self._on_error(note_id, exc)
                ),
                # MANDATORY. `refresh` marshals its own collection reads and writes to the main
                # thread; holding Anki's single collection thread through the provider calls
                # would queue the NEXT answer behind them, under a modal "Processing…".
                uses_collection=False,
            )
        except Exception:
            self._locks.release(note_id)
            raise

    def _retry(self, note_id: int) -> None:
        self._retry_armed.discard(note_id)
        self._start(note_id)

    def _on_done(self, note_id: int, outcomes: list[FieldOutcome]) -> None:
        """Release the note, log what happened (names only), redraw it, run any follow-up."""
        self._locks.release(note_id)
        by_status: dict[str, list[str]] = {}
        for outcome in outcomes:
            by_status.setdefault(outcome.status, []).append(outcome.field)
        logger.info(
            "smart_notes: refreshed note %s after a review edit: %s",
            note_id,
            "; ".join(
                f"{status}={len(names)} {names}" for status, names in by_status.items()
            ),
        )
        if self._closed:
            return
        if by_status.get(STATUS_GENERATED):
            # The write raised no operation-changed event, so a reviewer showing this note
            # (a sibling card by now) is still drawing its cached copy. Redrawing reloads it;
            # the same card's re-shown question keeps its snapshot, so this cannot loop.
            anki_compat.redraw_reviewer_if_showing(note_id)
        errors = len(by_status.get(STATUS_ERROR, []))
        if errors:
            anki_compat.show_tooltip(
                t(
                    "Omnia: couldn't refresh {count} field(s) after your edit "
                    "— see the Omnia log.",
                    "Omnia: không làm mới được {count} field sau khi bạn sửa "
                    "— xem log của Omnia.",
                    count=errors,
                )
            )
        self._follow_up(note_id)

    def _on_error(self, note_id: int, exc: Exception) -> None:
        """Release the note after the whole refresh raised (an unreadable note, a dead thread)."""
        self._locks.release(note_id)
        logger.error(
            "smart_notes: refresh after a review edit of note %s failed",
            note_id,
            exc_info=exc,
        )
        if self._closed:
            return
        anki_compat.show_tooltip(
            t(
                "Omnia: couldn't refresh the fields after your edit — see the Omnia log.",
                "Omnia: không làm mới được các field sau khi bạn sửa — xem log của Omnia.",
            )
        )
        self._follow_up(note_id)

    def _follow_up(self, note_id: int) -> None:
        """Start the run for edits that arrived while this note was being refreshed."""
        if note_id in self._pending:
            self._start(note_id)

    # --- helpers -----------------------------------------------------------------------------
    def _enabled_settings(
        self, given: Optional[SmartNotesSettings] = None
    ) -> Optional[SmartNotesSettings]:
        """The settings (``given``, else the current ones) when the feature is on, else None."""
        if self._closed:
            return None
        settings = given if given is not None else self._settings_provider()
        if settings is None or not settings.refresh_after_review_edit:
            return None
        return settings

    def _timer(self, work: Callable[[], None]) -> Callable[[], None]:
        """``work`` made safe to arm on a timer: inert after teardown, and never raising."""

        def fire() -> None:
            if not self._closed:
                self._safely("timer", work)

        return fire

    @staticmethod
    def _safely(what: str, work: Callable[[], None]) -> None:
        """Run ``work``, logging instead of raising — these all run inside Anki's reviewer."""
        try:
            work()
        except (
            Exception
        ):  # boundary: the reviewer must never crash because of this feature
            logger.exception("smart_notes: review-edit refresh (%s) failed", what)
