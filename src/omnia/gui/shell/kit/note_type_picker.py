"""A search-and-add picker for note types, shared by every settings dialog that scopes by them.

Search box on top (an editable dropdown of the note types not chosen yet, filtered as you type),
the chosen ones in a list below, each with a remove button. Selecting a row is what drives a
dialog's per-note-type editor, exactly as selecting a row of the old tick-list did.

The decisions — what the search offers, what Enter adds, the list's order, which names are
missing — belong to :class:`~omnia.gui.shell.kit.note_type_selection.NoteTypeSelection`; this module only
draws them and reports what changed.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Optional

from aqt.qt import (  # type: ignore[attr-defined]
    QAbstractItemView,
    QComboBox,
    QCompleter,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSize,
    QSizePolicy,
    QStackedWidget,
    Qt,
    QTimer,
    QToolButton,
    QVBoxLayout,
    QWidget,
    pyqtSignal,
)

from omnia.core.language.i18n import tr
from omnia.gui.shell.kit.note_type_selection import NoteTypeSelection, PickerTexts
from omnia.gui.shell.kit.widgets import hint_label


class _ChosenRow(QWidget):
    """One chosen note type: its name (marked when missing) and the × that removes it."""

    def __init__(self, text: str, tip: str, missing: bool, remove_tip: str) -> None:
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 2, 2, 2)
        self.label = QLabel(text)
        # A long name (or the missing marker) must not widen the row past the list: the ×
        # would scroll out of sight. The label gives way instead, and the tooltip has it all.
        self.label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.label.setToolTip(tip)
        if missing:
            font = self.label.font()
            font.setItalic(True)
            self.label.setFont(font)
        layout.addWidget(self.label, 1)
        self.remove = QToolButton()
        self.remove.setText("×")
        self.remove.setAutoRaise(True)
        self.remove.setToolTip(remove_tip)
        layout.addWidget(self.remove)


class NoteTypePicker(QWidget):
    """Choose note types by searching for them; list and select the chosen ones.

    Signals:
        chosenChanged(list): the chosen names, after an add or a remove.
        currentChanged(object): the selected chosen name, or None when nothing is selected.
    """

    chosenChanged = pyqtSignal(list)  # noqa: N815 (Qt signal naming)
    currentChanged = pyqtSignal(object)  # noqa: N815 (Qt signal naming)

    def __init__(
        self,
        available: Iterable[str],
        chosen: Iterable[str],
        texts: PickerTexts | None = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        """Build the picker. Nothing is selected until the dialog calls :meth:`select`.

        Args:
            available: The collection's note type names.
            chosen: The note types chosen on open, in their stored spelling. Any the collection
                lacks stay listed and marked.
            texts: The strings to show (Omnia's language by default; see :meth:`set_texts`).
            parent: Parent widget.
        """
        super().__init__(parent)
        self._selection = NoteTypeSelection(available, chosen)
        self._texts = texts or PickerTexts()
        self._current: str | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self._search_row())

        self._list = QListWidget()
        self._list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.currentRowChanged.connect(self._on_row_changed)
        self._empty = hint_label(self, "")
        self._empty.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._pages = QStackedWidget()
        self._pages.addWidget(self._empty)
        self._pages.addWidget(self._list)
        layout.addWidget(self._pages, 1)

        self.set_texts(self._texts)

    # -- public API ---------------------------------------------------------------------
    def chosen(self) -> list[str]:
        """The chosen note types, in list order."""
        return self._selection.chosen()

    def current(self) -> str | None:
        """The selected chosen note type, or None."""
        return self._current

    def select(self, name: str) -> None:
        """Select ``name``'s row (in any spelling); a name that is not chosen is ignored."""
        for row, chosen in enumerate(self.chosen()):
            if chosen.strip().casefold() == name.strip().casefold():
                self._list.setCurrentRow(row)
                return

    def set_texts(self, texts: PickerTexts) -> None:
        """Re-label everything in ``texts``' language (keeps the choice and the selection)."""
        self._texts = texts
        self._search.lineEdit().setPlaceholderText(tr(texts.placeholder))
        self._add.setText(tr(texts.add))
        self._empty.setText(tr(texts.empty))
        self._rebuild(self._current)

    # -- construction -------------------------------------------------------------------
    def _search_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self._search = QComboBox()
        self._search.setEditable(True)
        # Typing is a search, never a new entry: only the collection's note types can be added.
        self._search.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        completer = QCompleter(self._search.model(), self._search)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        completer.activated.connect(self._request_add)
        self._search.setCompleter(completer)
        self._search.activated.connect(
            lambda index: self._request_add(self._search.itemText(index))
        )
        self._search.lineEdit().returnPressed.connect(
            lambda: self._request_add(self._search.currentText())
        )
        row.addWidget(self._search, 1)
        self._add = QPushButton()
        self._add.clicked.connect(lambda: self._request_add(self._search.currentText()))
        row.addWidget(self._add)
        return row

    # -- behaviour ----------------------------------------------------------------------
    def _request_add(self, text: str) -> None:
        """Add what ``text`` names once Qt has finished delivering the pick.

        Deferred because a pick arrives as SEVERAL signals (the completer's, the combo's, Enter),
        some still holding an index into the search's model and some setting the edit text
        after the fact. Rebuilding that model or clearing the text inside the first of them
        would leave the others reading a row that is gone and re-typing the name just added.
        Running more than once is harmless: an already-chosen name no longer resolves.
        """
        QTimer.singleShot(0, lambda: self._add_text(text))

    def _add_text(self, text: str) -> None:
        """Add what ``text`` names and select it; a name that resolves to nothing stays typed."""
        name = self._selection.add(text)
        if name is None:
            return
        self._rebuild(name)
        self.chosenChanged.emit(self.chosen())

    def _remove(self, name: str) -> None:
        chosen = self.chosen()
        if not self._selection.remove(name):
            return
        # Keep the selection near where it was: the next row, or the new last one.
        rest = self.chosen()
        index = min(chosen.index(name), len(rest) - 1)
        follow = self._current if self._current != name else None
        if follow is None and rest:
            follow = rest[index]
        self._rebuild(follow)
        self.chosenChanged.emit(rest)

    def _rebuild(self, select: str | None) -> None:
        """Redraw the list and the search's choices, then select ``select`` (if chosen)."""
        chosen = self.chosen()
        self._list.blockSignals(True)
        self._list.clear()
        for name in chosen:
            missing = self._selection.is_missing(name)
            label = self._selection.label(name, self._texts)
            row = _ChosenRow(
                label,
                f"{label}\n\n{tr(self._texts.missing_tip)}" if missing else label,
                missing,
                tr(self._texts.remove_tip),
            )
            row.remove.clicked.connect(lambda _on=False, n=name: self._remove(n))
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, row.sizeHint().height()))
            self._list.addItem(item)
            self._list.setItemWidget(item, row)
        target = select if select in chosen else None
        self._list.setCurrentRow(chosen.index(target) if target is not None else -1)
        self._list.blockSignals(False)
        self._pages.setCurrentWidget(self._list if chosen else self._empty)

        self._search.blockSignals(True)
        self._search.clear()
        self._search.addItems(self._selection.addable())
        self._search.setCurrentIndex(-1)
        self._search.clearEditText()
        self._search.blockSignals(False)

        if target != self._current:
            self._current = target
            self.currentChanged.emit(target)

    def _on_row_changed(self, row: int) -> None:
        chosen = self.chosen()
        name = chosen[row] if 0 <= row < len(chosen) else None
        if name != self._current:
            self._current = name
            self.currentChanged.emit(name)
