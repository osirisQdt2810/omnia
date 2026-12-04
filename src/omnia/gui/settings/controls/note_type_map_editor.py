"""A setting kept per note type, as a native Qt control: :class:`NoteTypeMapEditor`.

The settings page draws a ``note_type_map`` itself (``web/04-map.js``); a native dialog that has
one — the Sample Library's Note type features — draws it here, with the same parts: the shared
:class:`~omnia.gui.note_type_picker.NoteTypePicker` choosing the note types on the left, and the
selected one's entry on the right, each value through the shared
:class:`~omnia.gui.settings.config_form.ConfigFieldEditor`, its field pickers offering THAT note
type's fields.

Thin glue: what an added note type starts with and what a save writes are the caller's
decisions (pure), handed in as values and read back as values.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, Optional

from aqt.qt import (  # type: ignore[attr-defined]
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QWidget,
)

from omnia.core.i18n import Text, tr
from omnia.core.plugin import ConfigField
from omnia.gui.note_type_picker import NoteTypePicker
from omnia.gui.settings.config_form import ConfigFieldEditor
from omnia.gui.widgets import hint_label

_SELECT = Text(
    "Select a note type on the left to see its settings.",
    "Chọn một note type bên trái để xem cài đặt của nó.",
)


class _EntryForm(QWidget):
    """One note type's entry: a labelled control per entry field."""

    def __init__(
        self,
        fields: Sequence[ConfigField],
        values: Mapping[str, Any],
        note_fields: Sequence[str],
    ) -> None:
        super().__init__()
        self._editors: dict[str, ConfigFieldEditor] = {}
        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(10)
        for field in fields:
            editor = ConfigFieldEditor(field, values.get(field.key), fields=note_fields)
            self._editors[field.key] = editor
            label = QLabel(tr(field.label))
            if field.help:
                label.setToolTip(tr(field.help))
                editor.widget.setToolTip(tr(field.help))
            form.addRow(label, editor.widget)

    def values(self) -> dict[str, Any]:
        return {key: editor.value() for key, editor in self._editors.items()}


class NoteTypeMapEditor(QWidget):
    """The note types of a ``{note type: entry}`` setting, and the selected one's entry."""

    def __init__(
        self,
        entry_fields: Sequence[ConfigField],
        rows: Mapping[str, Mapping[str, Any]],
        *,
        available: Sequence[str],
        fields_of: Callable[[str], Sequence[str]],
        new_row: Callable[[str], Mapping[str, Any]],
        parent: Optional[QWidget] = None,
    ) -> None:
        """Build the editor; nothing is read back until :meth:`values`.

        Args:
            entry_fields: The schema of one entry.
            rows: The note types listed on open, each with its entry's current values.
            available: The collection's note types (what the search can add).
            fields_of: A note type's field names, for its field pickers.
            new_row: The values a note type added here starts with.
            parent: Parent widget.
        """
        super().__init__(parent)
        self._fields = tuple(entry_fields)
        self._rows = {name: dict(values) for name, values in rows.items()}
        self._opened = list(self._rows)
        self._fields_of = fields_of
        self._new_row = new_row
        self._forms: dict[str, _EntryForm] = {}

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._picker = NoteTypePicker(available, self._opened)
        self._picker.setMinimumWidth(220)
        self._picker.currentChanged.connect(self._show)
        layout.addWidget(self._picker, 2)

        self._pages = QStackedWidget()
        self._empty = hint_label(self, tr(_SELECT))
        self._pages.addWidget(self._empty)
        layout.addWidget(self._pages, 3)
        if self._rows:
            self._picker.select(next(iter(self._rows)))

    def values(self) -> dict[str, dict[str, Any]]:
        """Every listed note type's entry, as edited (as opened, for one never selected)."""
        return {
            name: (
                self._forms[name].values()
                if name in self._forms
                else dict(self._starting(name))
            )
            for name in self._picker.chosen()
        }

    def removed(self) -> list[str]:
        """The note types listed on open that are no longer listed."""
        chosen = set(self._picker.chosen())
        return [name for name in self._opened if name not in chosen]

    def _starting(self, name: str) -> Mapping[str, Any]:
        """What ``name``'s entry shows first: as opened, or a new entry for one just added."""
        if name not in self._rows:
            self._rows[name] = dict(self._new_row(name))
        return self._rows[name]

    def _show(self, name: Optional[str]) -> None:
        if name is None:
            self._pages.setCurrentWidget(self._empty)
            return
        form = self._forms.get(name)
        if form is None:
            form = _EntryForm(self._fields, self._starting(name), self._fields_of(name))
            self._forms[name] = form
            self._pages.addWidget(form)
        self._pages.setCurrentWidget(form)
