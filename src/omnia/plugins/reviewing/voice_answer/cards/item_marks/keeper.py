"""Keeps the item fields marked in the card templates (:class:`ItemMarkKeeper`)."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.config.note_types import NoteTypeSettings
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.cards.item_marks.plan import (
    MarkPlan,
)

if TYPE_CHECKING:
    from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

logger = get_logger()

#: Long enough for the main window to settle after the profile opens, and for a sync on open to
#: bring another computer's templates first (Anki holds the timer back while one runs).
START_DELAY_MS = 2000
#: After a change, so the several operations of one action are looked at once.
SETTLE_MS = 300


class ItemMarkKeeper:
    """Writes the marks "Hide" needs, whenever a template has lost them or the settings ask
    for others.

    It looks when it starts (the settings were saved, or Anki opened), after a sync and after
    any operation that changed a note type (a template edited, a sample updated). A look that
    finds nothing to write only reads. What it writes joins the learner's own last undo step,
    after a backup of the collection.

    Args:
        scoped: Voice Answer's settings on each note type and card.
    """

    def __init__(self, scoped: NoteTypeSettings[VoiceAnswerSettings]) -> None:
        self._plan = MarkPlan(scoped)
        # The look asked last: a timer of an earlier one does nothing.
        self._asked = 0

    def start(self) -> None:
        """Look once the main window has settled."""
        self._ask(START_DELAY_MS)

    def close(self) -> None:
        """Drop the look that is waiting."""
        self._asked += 1

    def hooks(self) -> list[tuple[str, Callable[..., None]]]:
        """The Anki hooks to subscribe while the feature is on."""
        return [
            ("sync_did_finish", self._on_sync),
            ("operation_did_execute", self._on_operation),
        ]

    def _on_sync(self) -> None:
        self._ask(SETTLE_MS)

    def _on_operation(self, changes: Any, _handler: Optional[object]) -> None:
        if getattr(changes, "notetype", False):
            self._ask(SETTLE_MS)

    def _ask(self, delay_ms: int) -> None:
        self._asked += 1
        asked = self._asked
        anki_compat.single_shot(delay_ms, lambda: self._look(asked))

    def _look(self, asked: int) -> None:
        """Write the backs that differ, if any still does."""
        # Something undone waits to be redone, and a write would throw it away.
        if asked != self._asked or anki_compat.can_redo():
            return
        if not self._changed():
            return
        if not anki_compat.backup_collection("before marking the fields to hide"):
            return
        # The reviewer as initiator: the card being studied is not drawn again under the learner.
        anki_compat.run_collection_op(
            self._write,
            on_failure=self._failed,
            initiator=anki_compat.main_window().reviewer,
        )

    def _changed(self, col: Optional[Any] = None) -> dict[str, dict[str, str]]:
        """``{note type: {template name: new back}}`` of the backs that differ."""
        found = {}
        for note_type_id, name in anki_compat.note_type_id_names(col):
            templates = anki_compat.note_type_template_sources(name, col)
            backs = self._plan.changed(str(note_type_id), templates)
            if backs:
                found[name] = backs
        return found

    def _write(self, col: Any) -> Any:
        """On the collection thread: the backs as they are now, marked."""

        def write() -> Any:
            changes = None  # each is a note type saved, so the last one tells it all
            for name, backs in self._changed(col).items():
                changes = anki_compat.set_template_backs(col, name, backs)
                logger.info("voice_answer: marked %s of %r", sorted(backs), name)
            return changes

        return anki_compat.join_last_step(
            col, t("Mark the fields to hide", "Đánh dấu các field cần ẩn"), write
        )

    @staticmethod
    def _failed(error: Exception) -> None:
        logger.error("voice_answer: could not mark the card templates", exc_info=error)
