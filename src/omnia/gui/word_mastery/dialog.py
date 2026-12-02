"""Bespoke settings dialog for Word Mastery: which note types, what each template is for, and the
thresholds.

The generic settings form renders a plugin's FLAT options, but the per-note-type roles are a map
(``{note type: {enabled, core_templates, relation_templates, truth_templates}}``) whose values
name card TEMPLATES, which only exist inside one note type. So the plugin declares this dialog,
and draws its flat thresholds here too with the same :class:`ConfigFieldEditor` the other
bespoke panels use.

Shape: note types down the left (ticked = managed); for the highlighted one, one row per card
template with its role (Core / Truth / Relation / Not used); the thresholds below.

What it must never do (CONVENTIONS Part 2): rebuild the stored map from what this build knows.
It reads the RAW section and merges each edit onto the stored entry
(:class:`~omnia.plugins.word_mastery.config.NoteTypeMap`), so a note type this collection lacks,
a key a newer Omnia added and a template that was renamed all survive a save.
"""

from __future__ import annotations

from typing import Any, Optional

from aqt.qt import (  # type: ignore[attr-defined]
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QStackedWidget,
    Qt,
    QVBoxLayout,
    QWidget,
)

from omnia.core import anki_compat
from omnia.core.config.schema import schema_from_model
from omnia.core.logging import get_logger
from omnia.gui.config_form import ConfigFieldEditor
from omnia.gui.widgets import hint_label
from omnia.plugins.word_mastery.config import (
    NoteTypeMap,
    TemplateRole,
    WordMasterySettings,
)

logger = get_logger("word_mastery")

_PLUGIN_ID = "word_mastery"
_MISSING_SUFFIX = " — not in this collection"
_STALE_SUFFIX = " — not in this note type"


class _RolesEditor(QWidget):
    """One note type's templates, each with its role."""

    def __init__(
        self,
        assigned: dict[str, TemplateRole],
        present: set[str],
        parent: Optional[QWidget] = None,
    ) -> None:
        """Build the rows.

        Args:
            assigned: Every template's starting role, in display order.
            present: The templates the note type has now; the rest are stale names kept from the
                stored settings.
            parent: Parent widget.
        """
        super().__init__(parent)
        self._initial = dict(assigned)
        self._combos: dict[str, QComboBox] = {}
        form = QFormLayout(self)
        roles = [role.value for role in TemplateRole]
        for template, role in assigned.items():
            combo = QComboBox()
            combo.addItems(roles)
            combo.setCurrentText(role.value)
            self._combos[template] = combo
            label = template if template in present else template + _STALE_SUFFIX
            form.addRow(QLabel(label), combo)
        if not assigned:
            form.addRow(QLabel("This note type has no card templates here."))

    def assigned(self) -> dict[str, TemplateRole]:
        """Every template's chosen role."""
        return {t: TemplateRole(c.currentText()) for t, c in self._combos.items()}

    @property
    def is_touched(self) -> bool:
        """A role was changed since the editor was built."""
        return self.assigned() != self._initial


class WordMasteryDialog(QDialog):
    """Pick the managed note types, each template's role, and the thresholds."""

    def __init__(self, repo: Any, parent: Optional[QWidget] = None) -> None:
        """Build the dialog from the plugin's saved settings.

        Args:
            repo: The ``ConfigRepository`` (read on open, written on Save).
            parent: Parent widget.
        """
        super().__init__(parent)
        self._repo = repo
        self.setWindowTitle("Word Mastery — settings")
        self.resize(900, 680)
        self._section = repo.raw_section(_PLUGIN_ID)
        self._map = NoteTypeMap(self._section.get("note_types"))
        self._editors: dict[str, _RolesEditor] = {}
        self._in_collection = self._collection_note_types()
        self._names = self._in_collection + [
            n for n in self._map.names() if n not in self._in_collection
        ]

        root = QVBoxLayout(self)
        root.addWidget(
            hint_label(
                self,
                "Tick the note types whose relation cards Word Mastery manages, then give each "
                "card template a role. Core cards measure the word; the Truth card (the one you "
                "type) decides how well it is known; Relation cards (synonyms, antonyms, word "
                "family) stay locked until the word is secure. Card templates of every note "
                "type are told the card's stage either way.",
            )
        )
        columns = QHBoxLayout()
        columns.addWidget(self._note_type_column(), 1)
        self._stack = QStackedWidget()
        columns.addWidget(self._stack, 2)
        root.addLayout(columns, 1)
        root.addWidget(self._threshold_area(), 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)
        if self._list.count():
            self._list.setCurrentRow(0)

    # --- construction -----------------------------------------------------------------
    @staticmethod
    def _collection_note_types() -> list[str]:
        """Every note type name in the collection (empty on failure — never crash setup)."""
        try:
            return list(anki_compat.note_type_names())
        except Exception:
            logger.exception("word_mastery: could not read note type names")
            return []

    def _note_type_column(self) -> QWidget:
        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("<b>Note types</b>"))
        self._list = QListWidget()
        self._list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        present = set(self._in_collection)
        for name in self._names:
            item = QListWidgetItem(name if name in present else name + _MISSING_SUFFIX)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked
                if self._map.is_enabled(name)
                else Qt.CheckState.Unchecked
            )
            self._list.addItem(item)
        self._list.currentRowChanged.connect(self._on_note_type_changed)
        layout.addWidget(self._list, 1)
        layout.addWidget(
            hint_label(
                self,
                "Unticked note types are left alone — their roles are kept, not deleted.",
            )
        )
        return holder

    def _threshold_area(self) -> QWidget:
        """The flat thresholds, drawn from the settings model like the generic form."""
        holder = QWidget()
        form = QFormLayout(holder)
        self._fields: dict[str, ConfigFieldEditor] = {}
        for field in schema_from_model(WordMasterySettings):
            editor = ConfigFieldEditor(
                field, self._section.get(field.key, field.default)
            )
            editor.widget.setToolTip(field.help)
            label = QLabel(field.label)
            label.setToolTip(field.help)
            form.addRow(label, editor.widget)
            self._fields[field.key] = editor
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(holder)
        return scroll

    def _on_note_type_changed(self, row: int) -> None:
        if not 0 <= row < len(self._names):
            return
        name = self._names[row]
        editor = self._editors.get(name)
        if editor is None:
            templates = self._templates_of(name)
            editor = _RolesEditor(self._assigned(name, templates), set(templates))
            self._editors[name] = editor
            self._stack.addWidget(editor)
        self._stack.setCurrentWidget(editor)

    def _assigned(self, name: str, templates: list[str]) -> dict[str, TemplateRole]:
        typed: list[str] = []
        configured = name in self._map.names()
        if not configured:
            try:
                typed = anki_compat.note_type_typed_template_names(name)
            except Exception:
                logger.exception("word_mastery: could not read templates of %r", name)
        return TemplateRole.assign(
            templates, self._map.stored_roles(name), typed=typed, configured=configured
        )

    @staticmethod
    def _templates_of(name: str) -> list[str]:
        try:
            return list(anki_compat.note_type_template_names(name))
        except Exception:
            logger.exception("word_mastery: could not read templates of %r", name)
            return []

    # --- persistence ------------------------------------------------------------------
    def _save(self) -> None:
        """Write the note-type map and the thresholds back; stay open on any refusal."""
        from aqt.utils import showWarning

        values: dict[str, Any] = {
            key: editor.value() for key, editor in self._fields.items()
        }
        values["note_types"] = self._note_types_to_save()
        rejected = self._repo.section_rejects(_PLUGIN_ID, values)
        if rejected:
            showWarning(f"Omnia: Word Mastery settings not saved — {rejected}.")
            return
        try:
            self._repo.update_section(_PLUGIN_ID, values)
        # Broad at the UI boundary: what a failed write raises depends on the storage backend,
        # and narrowing it would report a failed save as a successful one.
        except Exception as exc:
            logger.exception("word_mastery: could not save settings")
            showWarning(f"Omnia: could not save the Word Mastery settings.\n\n{exc}")
            return
        self.accept()

    def _note_types_to_save(self) -> dict[str, Any]:
        """The whole map: what was stored, with only what the user changed written over it.

        An untouched stored entry is not rewritten at all, and a tick change alone flips only
        ``enabled`` — so an entry for a note type this collection lacks, or one holding keys a
        newer Omnia added, comes back exactly as it was stored.
        """
        current = NoteTypeMap(self._section.get("note_types"))
        stored = set(current.names())
        for row, name in enumerate(self._names):
            ticked = self._list.item(row).checkState() == Qt.CheckState.Checked
            editor = self._editors.get(name)
            if editor is not None and editor.is_touched:
                lists = TemplateRole.to_lists(editor.assigned())
            elif name in stored:
                if ticked != current.is_enabled(name):
                    current = NoteTypeMap(current.with_enabled(name, ticked))
                continue
            elif ticked:
                lists = TemplateRole.to_lists(
                    self._assigned(name, self._templates_of(name))
                )
            else:
                continue
            current = NoteTypeMap(
                current.with_edit(
                    name,
                    enabled=ticked,
                    core=lists["core"],
                    relation=lists["relation"],
                    truth=lists["truth"],
                )
            )
        return current.raw()
