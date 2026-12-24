"""Writes an answer into a field of its note (:class:`AnswerWriter`, glue)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import message_of, t
from omnia.core.system import anki_compat

logger = get_logger("assistant_panel")


class _GoneError(RuntimeError):
    """The note, or the field, is not there any more."""


class AnswerWriter:
    """Adds to, or replaces, one field, as one step of Anki's undo.

    Through Anki's own collection operation, so the card on screen is drawn again with it.
    """

    def save(
        self,
        note_id: int,
        field: str,
        html: str,
        replace: bool,
        done: Callable[[str], None],
    ) -> None:
        """Write ``html`` into ``field`` of note ``note_id``.

        Args:
            note_id: The note.
            field: The field's name.
            html: What to write.
            replace: In place of what the field holds; else after it.
            done: Called on the main thread with what went wrong (``""``: it is written).
        """

        def write(col: Any) -> Any:
            note = anki_compat.get_note_or_none(note_id, col)
            if note is None or field not in note:
                raise _GoneError(
                    t(
                        "The note or its field is not there any more: nothing was saved.",
                        "Note hoặc field đó không còn nữa: chưa lưu gì.",
                    )
                )
            before = str(note[field]).strip()
            note[field] = html if replace or not before else f"{before}<br><br>{html}"
            return anki_compat.update_notes([note], col)

        def failed(exc: Exception) -> None:
            if not isinstance(exc, _GoneError):
                logger.warning("assistant_panel: could not save an answer: %s", exc)
            done(message_of(exc))

        anki_compat.run_collection_op(
            write, on_success=lambda _changes: done(""), on_failure=failed
        )
