"""Edits the learner's quick asks, and the panel they are drawn in (:class:`QuickAskEditor`).

The view opens from the ⚡ in the pane's header (``web/03-quick-asks.js``) and saves as it changes:
``quick-asks`` answers what is stored with the collection's note types (their fields to insert,
their cards to offer an ask on), ``save-quick-asks`` stores the list, and the ids deleted from it
(:class:`~omnia.core.intelligence.assistant.answering.quick_asks.QuickAskBook` merges it),
``card-button`` the panel's switch, and ``ask-shortcut`` records a key in Anki's own dialog, whose
answer is pushed back (``askShortcut``): a page cannot record one itself (ADR-042).

The panel reads all of it at each card, so nothing is applied here; a key is bound the next time
a review opens, as every reviewer key is.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant import AssistantSettings
from omnia.core.intelligence.assistant.answering.quick_asks import (
    QuickAsk,
    QuickAskBook,
)
from omnia.core.language.i18n import ShortcutLabel, t, tr

logger = get_logger("assistant")

#: Records a key: ``(current, label, then)``; ``then`` gets ``{value, display, takenBy}``.
Capture = Callable[[str, str, Callable[[dict[str, Any]], None]], None]


class QuickAskEditor:
    """The editor's ops (see the module docstring).

    Args:
        repo: The config repository.
        push: Sends ``(method, payload)`` to the page.
        parent: The window the key dialog opens over.
        note_types: The collection's note types, ``{id, name, fields, cards}`` each (read from
            Anki by default).
        capture: Records a key (Anki's dialog by default).
    """

    #: The most asks a post may hold: the page's bug, never a learner's list.
    MOST = 200

    def __init__(
        self,
        repo: Any,
        push: Callable[[str, dict[str, Any]], None],
        *,
        parent: Callable[[], Any] = lambda: None,
        note_types: Optional[Callable[[], list[dict[str, Any]]]] = None,
        capture: Optional[Capture] = None,
    ) -> None:
        self._book = QuickAskBook(repo)
        self._settings = AssistantSettings(repo)
        self._push = push
        self._parent = parent
        self._note_types = note_types or _note_types
        self._capture = capture or self._record

    def payload(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Everything the view draws, read afresh."""
        try:
            note_types = self._note_types()
        # Boundary: without the note types the asks are still edited, their cards kept.
        except Exception:
            logger.exception("assistant: could not read the note types")
            note_types = []
        shortcut = self._settings.card_shortcut()
        return {
            "asks": [self._row(ask) for ask in self._book.all()],
            "noteTypes": note_types,
            "button": self._settings.card_button(),
            "shortcut": {"value": shortcut, "display": self._display(shortcut)},
        }

    def save(self, data: dict[str, Any]) -> dict[str, Any]:
        """Store the list as posted, less the ids in ``deleted``."""
        posted = data.get("asks")
        if not isinstance(posted, list):
            return {"error": t("Nothing to save.", "Không có gì để lưu.")}
        rows = [row for row in posted[: self.MOST] if isinstance(row, dict)]
        deleted = data.get("deleted")
        ids = deleted if isinstance(deleted, list) else []
        self._book.save(rows, {ask_id for ask_id in ids if isinstance(ask_id, str)})
        return {"ok": True}

    def set_button(self, data: dict[str, Any]) -> None:
        """The panel's button in the bottom bar, on or off."""
        self._settings.set_card_button(data.get("on") is True)

    def record_shortcut(self, data: dict[str, Any]) -> None:
        """Record a key: an ask's (``row``, the page saves it with the list), or the panel's
        own (no ``row``: saved here)."""
        row = data.get("row")
        label = str(data.get("label", ""))[:80]

        def recorded(captured: dict[str, Any]) -> None:
            if row is None:
                self._settings.set_card_shortcut(str(captured.get("value", "")))
            self._push("askShortcut", {**captured, "row": row})

        self._capture(str(data.get("value", ""))[:40], label, recorded)

    def _record(
        self, current: str, label: str, then: Callable[[dict[str, Any]], None]
    ) -> None:
        # Deferred: a dialog opened from inside a bridge callback never composites.
        from omnia.core.system import anki_compat

        def show() -> None:
            from omnia.gui.shell.settings.form.controls.shortcut_capture import (
                ShortcutCaptureDialog,
            )

            dialog = ShortcutCaptureDialog(current, label, self._parent())
            if dialog.exec():
                then(dialog.captured().payload())

        anki_compat.single_shot(0, show)

    @classmethod
    def _row(cls, ask: QuickAsk) -> dict[str, Any]:
        return {
            "id": ask.id,
            "name": tr(ask.name),
            "text": ask.text,
            "shortcut": {"value": ask.shortcut, "display": cls._display(ask.shortcut)},
            "where": [scope.to_value() for scope in ask.where],
            "remember": ask.remember,
        }

    @staticmethod
    def _display(shortcut: str) -> str:
        return ShortcutLabel().native(shortcut) if shortcut else ""


def _note_types() -> list[dict[str, Any]]:
    """The collection's note types, by name."""
    from omnia.core.system import anki_compat

    ids = {name: str(ntid) for ntid, name in anki_compat.note_type_id_names()}
    return sorted(
        (
            {
                "id": ids.get(row["name"], ""),
                "name": row["name"],
                "fields": row["fields"],
                "cards": [template["name"] for template in row["templates"]],
            }
            for row in anki_compat.note_type_templates()
        ),
        key=lambda row: str(row["name"]).casefold(),
    )
