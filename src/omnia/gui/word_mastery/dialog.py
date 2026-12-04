"""Bespoke settings dialog for Word Mastery: which note types, what each template is for, and the
thresholds.

The generic settings form renders a plugin's FLAT options, but the per-note-type roles are a map
(``{note type: {enabled, core_templates, relation_templates, truth_templates}}``) whose values
name card TEMPLATES, which only exist inside one note type. So the plugin declares this dialog,
and draws its flat thresholds here too.

Shape: an EN / VI switch and the glossary in the header; note types and their templates' roles
(Core / Truth / Relation / Not used) on top, with the question formats the note type's
templates can show under them and what the roles mean beside them, and the note type's
answer overlay (:mod:`.overlay_editor`: which field to recall, its hint and its options, and
what the setup check found) under those; the thresholds below, grouped into titled sections (:data:`~.fields.SECTIONS`). Each threshold's
name is a link that opens its explanation in a non-modal help window — what it is, what it
changes, a worked example, the terms it uses — whose terms link on to the glossary. The words
live in :mod:`.help_content` and the per-language modules; this module only draws them.

Save runs the setup check over every ticked note type and lists what looks wrong, with
"Save anyway" and "Go back".

Numbers are SHOWN in the learner's units (85 %, 12 s) and STORED as before (0.85, 12000), with
an untouched value written back exactly as it was read (:class:`~.fields.ShownValue`).

What it must never do (CONVENTIONS Part 2): rebuild the stored map from what this build knows.
It reads the RAW section and merges each edit onto the stored entry
(:class:`~omnia.plugins.word_mastery.config.NoteTypeMap`), so a note type this collection lacks,
a key a newer Omnia added and a template that was renamed all survive a save.
"""

from __future__ import annotations

import html
import json
from collections.abc import Callable
from typing import Any, Optional

from aqt.qt import (  # type: ignore[attr-defined]
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLocale,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    Qt,
    QTextBrowser,
    QUrl,
    QVBoxLayout,
    QWidget,
)

from omnia.core import anki_compat, i18n
from omnia.core.config.schema import schema_from_model
from omnia.core.i18n import UiLanguage
from omnia.core.logging import get_logger
from omnia.core.plugin import ConfigField
from omnia.gui.note_type_picker import NoteTypePicker
from omnia.gui.note_type_selection import PickerTexts
from omnia.gui.widgets import hint_label, localize_buttons
from omnia.gui.word_mastery.fields import SECTIONS, SettingRow, ShownValue, Unit
from omnia.gui.word_mastery.help_content import (
    SETTING_SCHEME,
    TERM_SCHEME,
    HelpBook,
    HelpText,
)
from omnia.gui.word_mastery.overlay_editor import (
    OverlayEditor,
    SetupInspector,
    setting_link,
)
from omnia.plugins.word_mastery.config import (
    NoteTypeMap,
    OverlayEdit,
    TemplateRole,
    WordMasterySettings,
)
from omnia.plugins.word_mastery.domain.formats import SupportedFormats
from omnia.plugins.word_mastery.domain.overlay.spec import (
    OVERLAY_TEMPLATES,
    OverlaySpec,
)
from omnia.plugins.word_mastery.domain.roles import NoteTypeRoles
from omnia.plugins.word_mastery.domain.setup_checks import SetupWarning

logger = get_logger("word_mastery")

_PLUGIN_ID = "word_mastery"
#: The sections drawn in each of the two columns, by id (reading order: down, then across).
_COLUMNS = (("stages", "format"), ("relations", "grading", "templates"))
_CONTROL_WIDTH = 124
_HELP_WIDTH = 560
_PAGE_MIN_HEIGHT = 430
_GLOSSARY = "glossary"


class _NumberBox(QDoubleSpinBox):
    """A spin box that writes its number the way :meth:`Unit.text` does: a dot, no padding.

    The C locale, whatever the system's: a Vietnamese or German locale would otherwise show
    ``4,00`` next to percentages, the mix the old form had.
    """

    def __init__(self, unit: Unit, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._unit = unit
        self.setLocale(QLocale.c())
        self.setDecimals(unit.decimals)
        self.setSingleStep(1.0)
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.setFixedWidth(_CONTROL_WIDTH)

    def textFromValue(self, value: float) -> str:  # noqa: N802 (Qt override)
        return self._unit.text(value)


class _SettingControl:
    """One threshold: its link-styled label and its control, in the learner's units."""

    def __init__(
        self,
        row: SettingRow,
        field: ConfigField,
        stored: Any,
        on_help: Callable[[str], None],
    ) -> None:
        self.key = row.key
        self.unit = row.unit
        self._field = field
        self._value = ShownValue.of(row.unit, stored, field.default)
        self.label = QLabel()
        self.label.setTextFormat(Qt.TextFormat.RichText)
        self.label.setWordWrap(True)
        self.label.setTextInteractionFlags(
            Qt.TextInteractionFlag.LinksAccessibleByMouse
            | Qt.TextInteractionFlag.LinksAccessibleByKeyboard
        )
        self.label.linkActivated.connect(lambda _href: on_help(self.key))
        self.widget: QWidget
        if row.unit is Unit.SWITCH:
            self.widget = QCheckBox()
            self.widget.setChecked(bool(self._value.original))
        else:
            box = _NumberBox(row.unit)
            low = 0.0 if field.minimum is None else float(field.minimum)
            high = 1_000_000.0 if field.maximum is None else float(field.maximum)
            box.setRange(row.unit.shown(low), row.unit.shown(high))
            box.setValue(self._value.shown)
            self.widget = box

    def value(self) -> Any:
        """The value to store (the original one when the control was not changed)."""
        if self.unit is Unit.SWITCH:
            return self.widget.isChecked()
        return self._value.to_store(self.widget.value())

    def retranslate(self, text: HelpText) -> None:
        """Label, suffix and tooltip in ``text``'s language."""
        label = html.escape(text.settings[self.key].label)
        self.label.setText(
            f'<a href="{SETTING_SCHEME}:{self.key}" style="text-decoration:none">'
            f"{label}&nbsp;ⓘ</a>"
        )
        tip = text.ui["link_tip"]
        self.label.setToolTip(tip)
        self.widget.setToolTip(tip)
        if isinstance(self.widget, _NumberBox):
            self.widget.setSuffix(text.units[self.unit.value])

    def facts(self, text: HelpText) -> str:
        """The line under a help page's title: now, default, and how it is stored."""
        suffix = text.units[self.unit.value]
        if self.unit is Unit.SWITCH:
            current, default = self.widget.isChecked(), bool(self._field.default)
            shown = {True: "✓", False: "✗"}
            now_text, default_text = shown[current], shown[default]
        else:
            now_text = self.unit.text(self.widget.value(), suffix)
            default_text = self.unit.text(self.unit.shown(self._field.default), suffix)
        return text.ui["facts"].format(
            current=now_text,
            default=default_text,
            key=self.key,
            stored=json.dumps(self.value()),
        )


class _HelpWindow(QDialog):
    """A non-modal reader for setting pages, glossary entries and the glossary itself.

    One window per settings dialog: following a term link replaces the page, Back returns to
    the previous one.
    """

    def __init__(
        self,
        book: HelpBook,
        facts: Callable[[str, str], str],
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._book = book
        self._facts = facts
        self._language = "en"
        self._history: list[tuple[str, str]] = []
        self.setModal(False)
        self.setMaximumWidth(_HELP_WIDTH)
        self.resize(_HELP_WIDTH, 640)
        layout = QVBoxLayout(self)
        self._browser = QTextBrowser(self)
        self._browser.setOpenLinks(False)
        self._browser.document().setDocumentMargin(10)
        self._browser.anchorClicked.connect(self._follow)
        layout.addWidget(self._browser, 1)
        row = QHBoxLayout()
        self._back = QPushButton(self)
        self._back.clicked.connect(self._go_back)
        self._glossary = QPushButton(self)
        self._glossary.clicked.connect(lambda: self.open_page(_GLOSSARY, ""))
        close = localize_buttons(
            QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        )
        self._close_buttons = close
        close.rejected.connect(self.close)
        row.addWidget(self._back)
        row.addWidget(self._glossary)
        row.addStretch(1)
        row.addWidget(close)
        layout.addLayout(row)

    def set_language(self, language: str) -> None:
        """Re-render the open page in ``language``."""
        self._language = language
        text = self._book.text(language)
        self.setWindowTitle(text.ui["help_window"])
        self._back.setText(text.ui["back"])
        self._glossary.setText(text.ui["glossary_button"])
        localize_buttons(self._close_buttons)
        if self._history:
            self._render(*self._history[-1])

    def open_page(self, kind: str, target: str) -> None:
        """Show a page (``setting``/``term``/``glossary``) and bring the window forward."""
        if not self._history or self._history[-1] != (kind, target):
            self._history.append((kind, target))
        self._render(kind, target)
        self.show()
        self.raise_()
        self.activateWindow()

    def _render(self, kind: str, target: str) -> None:
        book, language = self._book, self._language
        if kind == SETTING_SCHEME:
            page = book.setting_markdown(
                target, language, self._facts(target, language)
            )
        elif kind == TERM_SCHEME:
            page = book.term_markdown(target, language)
        else:
            page = book.glossary_markdown(language)
        self._browser.setMarkdown(page)
        self._back.setEnabled(len(self._history) > 1)

    def _follow(self, url: QUrl) -> None:
        scheme, target = url.scheme(), url.path()
        if scheme in (SETTING_SCHEME, TERM_SCHEME) and target:
            self.open_page(scheme, target)

    def _go_back(self) -> None:
        if len(self._history) > 1:
            self._history.pop()
            self._render(*self._history[-1])


class _RolesEditor(QWidget):
    """One note type's templates, each with its role and overlay switch, and the formats."""

    def __init__(
        self,
        assigned: dict[str, TemplateRole],
        present: set[str],
        formats: SupportedFormats,
        on_link: Callable[[str], None],
        parent: Optional[QWidget] = None,
        *,
        overlay: Optional[OverlaySpec] = None,
        on_change: Callable[[], None] = lambda: None,
    ) -> None:
        """Build the rows.

        Args:
            assigned: Every template's starting role, in display order.
            present: The templates the note type has now; the rest are stale names kept from the
                stored settings.
            formats: The question formats the note type's templates can show, as stored.
            on_link: Opens a ``term:``/``setting:`` link in the help window.
            parent: Parent widget.
            overlay: The note type's stored overlay settings (each template's switch); None:
                none stored.
            on_change: Called after a role or an overlay switch changes.
        """
        super().__init__(parent)
        overlay = overlay or OverlaySpec()
        self._initial = dict(assigned)
        self._initial_formats = formats.values()
        self._combos: dict[str, QComboBox] = {}
        self._stale: dict[str, QLabel] = {}
        # Overlay switches: a template with a stored switch, or one the user clicked, keeps its
        # own; every other one follows its role (on for Core and Truth).
        self._overlay_boxes: dict[str, QCheckBox] = {}
        self._own_switch = set(overlay.templates)
        self._clicked: set[str] = set()
        self._on_change = on_change
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setColumnStretch(0, 1)
        self._overlay_header = QLabel()
        self._overlay_header.setTextFormat(Qt.TextFormat.RichText)
        self._overlay_header.linkActivated.connect(on_link)
        grid.addWidget(self._overlay_header, 0, 2, Qt.AlignmentFlag.AlignHCenter)
        for row, (template, role) in enumerate(assigned.items(), start=1):
            combo = QComboBox()
            # Labelled by retranslate(); the role's value rides on each item as its data.
            for each in TemplateRole:
                combo.addItem(each.value, each.value)
            combo.setCurrentIndex(combo.findData(role.value))
            combo.currentIndexChanged.connect(
                lambda _index, t=template: self._role_changed(t)
            )
            self._combos[template] = combo
            label = QLabel(template)
            label.setWordWrap(True)
            if template not in present:
                self._stale[template] = label
            box = QCheckBox()
            box.setChecked(overlay.templates.get(template, role.overlay_default))
            box.clicked.connect(lambda _on, t=template: self._overlay_clicked(t))
            self._overlay_boxes[template] = box
            grid.addWidget(label, row, 0)
            grid.addWidget(combo, row, 1)
            grid.addWidget(box, row, 2, Qt.AlignmentFlag.AlignHCenter)
        rows = len(assigned) + 1
        self._empty = QLabel()
        self._empty.setWordWrap(True)
        self._empty.setVisible(not assigned)
        grid.addWidget(self._empty, rows, 0, 1, 3)
        grid.addLayout(self._formats_row(on_link), rows + 1, 0, 1, 3)
        grid.setRowStretch(rows + 2, 1)

    def _role_changed(self, template: str) -> None:
        if template not in self._own_switch and template not in self._clicked:
            role = TemplateRole(self._combos[template].currentData())
            self._overlay_boxes[template].setChecked(role.overlay_default)
        self._on_change()

    def _overlay_clicked(self, template: str) -> None:
        self._clicked.add(template)
        self._on_change()

    def overlay_switches(self) -> dict[str, bool]:
        """The templates with their own overlay switch (stored or clicked), as shown now."""
        return {
            t: box.isChecked()
            for t, box in self._overlay_boxes.items()
            if t in self._own_switch or t in self._clicked
        }

    def overlay_changes(self) -> dict[str, bool]:
        """The switches the user clicked, to merge onto the stored ``overlay_templates``."""
        return {t: self._overlay_boxes[t].isChecked() for t in sorted(self._clicked)}

    def _formats_row(self, on_link: Callable[[str], None]) -> QHBoxLayout:
        """The link-styled label, then one checkbox per question format."""
        row = QHBoxLayout()
        self._formats_label = QLabel()
        self._formats_label.setTextFormat(Qt.TextFormat.RichText)
        self._formats_label.setWordWrap(True)
        self._formats_label.linkActivated.connect(on_link)
        row.addWidget(self._formats_label, 1)
        self._format_boxes: dict[str, QCheckBox] = {}
        for value in SupportedFormats().values():
            box = QCheckBox(value)
            box.setChecked(value in self._initial_formats)
            box.toggled.connect(lambda on, b=box: self._keep_one_checked(b, on))
            self._format_boxes[value] = box
            row.addWidget(box)
        return row

    def _keep_one_checked(self, box: QCheckBox, on: bool) -> None:
        """A note type's cards must be askable somehow: the last format cannot go."""
        if not on and not self.formats_checked():
            box.setChecked(True)

    def retranslate(self, text: HelpText) -> None:
        """Role names, stale-template labels, the empty message and the formats label."""
        for combo in self._combos.values():
            for index in range(combo.count()):
                role = TemplateRole(combo.itemData(index))
                combo.setItemText(index, text.ui[f"role_{role.key}"])
        for template, label in self._stale.items():
            label.setText(template + text.ui["stale_suffix"])
        self._empty.setText(text.ui["no_templates"])
        self._overlay_header.setText(
            setting_link(OVERLAY_TEMPLATES, text.ui["overlay_column"])
        )
        self._overlay_header.setToolTip(text.ui["link_tip"])
        label = html.escape(text.ui["formats_label"])
        self._formats_label.setText(
            f'<a href="{TERM_SCHEME}:supported_formats" style="text-decoration:none">'
            f"{label}&nbsp;ⓘ</a>"
        )
        self._formats_label.setToolTip(text.ui["link_tip"])

    def assigned(self) -> dict[str, TemplateRole]:
        """Every template's chosen role."""
        return {t: TemplateRole(c.currentData()) for t, c in self._combos.items()}

    def formats_checked(self) -> list[str]:
        """The ticked question formats, easiest first."""
        return [v for v, box in self._format_boxes.items() if box.isChecked()]

    def formats(self) -> Optional[list[str]]:
        """The formats to store, or None when they were not changed (stored as they were)."""
        checked = self.formats_checked()
        return None if checked == self._initial_formats else checked

    @property
    def is_touched(self) -> bool:
        """A role or a format was changed since the editor was built."""
        return self.assigned() != self._initial or self.formats() is not None


class WordMasteryDialog(QDialog):
    """Pick the managed note types, each template's role, and the thresholds."""

    def __init__(self, repo: Any, parent: Optional[QWidget] = None) -> None:
        """Build the dialog from the plugin's saved settings.

        Args:
            repo: The ``ConfigRepository`` (read on open, written on Save; the EN / VI switch
                is a mirror of Omnia's interface language and switches it at once).
            parent: Parent widget.
        """
        super().__init__(parent)
        self._repo = repo
        self.resize(980, 900)
        self._section = repo.raw_section(_PLUGIN_ID)
        self._map = NoteTypeMap(self._section.get("note_types"))
        self._editors: dict[str, _RolesEditor] = {}
        self._overlay_editors: dict[str, OverlayEditor] = {}
        self._inspector = SetupInspector(repo)
        self._in_collection = self._collection_note_types()
        self._names = self._in_collection + [
            n for n in self._map.names() if n not in self._in_collection
        ]
        self._book = HelpBook.shipped()
        self._language_store = UiLanguage(repo)
        self._language = i18n.language()
        self._language_buttons: dict[str, QPushButton] = {}
        self._controls: dict[str, _SettingControl] = {}
        self._sections: dict[str, tuple[QGroupBox, QLabel]] = {}
        self._help = _HelpWindow(self._book, self._facts, self)

        root = QVBoxLayout(self)
        root.setSpacing(10)
        root.addLayout(self._header())
        self._intro = hint_label(self, "")
        root.addWidget(self._intro)
        # The note type part grew the answer overlay: it shares the height with the thresholds.
        root.addLayout(self._roles_area(), 1)
        root.addWidget(self._threshold_area(), 1)

        self._buttons = localize_buttons(
            QDialogButtonBox(
                QDialogButtonBox.StandardButton.Save
                | QDialogButtonBox.StandardButton.Cancel
            )
        )
        self._buttons.accepted.connect(self._save)
        self._buttons.rejected.connect(self.reject)
        root.addWidget(self._buttons)
        self._retranslate()
        chosen = self._picker.chosen()
        if chosen:
            self._picker.select(chosen[0])

    # --- construction -----------------------------------------------------------------
    @staticmethod
    def _collection_note_types() -> list[str]:
        """Every note type name in the collection (empty on failure — never crash setup)."""
        try:
            return list(anki_compat.note_type_names())
        except Exception:
            logger.exception("word_mastery: could not read note type names")
            return []

    def _header(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self._title = QLabel()
        font = self._title.font()
        if font.pointSizeF() > 0:
            font.setPointSizeF(font.pointSizeF() * 1.35)
        font.setBold(True)
        self._title.setFont(font)
        row.addWidget(self._title)
        row.addStretch(1)
        self._glossary_button = QPushButton()
        self._glossary_button.clicked.connect(
            lambda: self._help.open_page(_GLOSSARY, "")
        )
        row.addWidget(self._glossary_button)
        row.addSpacing(12)
        self._language_label = hint_label(self, "")
        self._language_label.setWordWrap(False)
        row.addWidget(self._language_label)
        group = QButtonGroup(self)
        group.setExclusive(True)
        for code, label, _name in i18n.LANGUAGES:
            button = QPushButton(label)
            button.setCheckable(True)
            button.setChecked(code == self._language)
            self._language_buttons[code] = button
            button.setFixedWidth(44)
            button.clicked.connect(lambda _on, c=code: self._on_language(c))
            group.addButton(button)
            row.addWidget(button)
        return row

    def _roles_area(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self._types_box = QGroupBox()
        types = QVBoxLayout(self._types_box)
        self._picker = NoteTypePicker(self._in_collection, self._chosen_on_open())
        self._picker.setMinimumHeight(150)
        self._picker.currentChanged.connect(self._on_note_type_changed)
        types.addWidget(self._picker, 1)
        self._types_hint = hint_label(self, "")
        types.addWidget(self._types_hint)
        row.addWidget(self._types_box, 2)

        self._roles_box = QGroupBox()
        roles = QHBoxLayout(self._roles_box)
        self._stack = QStackedWidget()
        self._no_selection = QLabel()
        self._no_selection.setWordWrap(True)
        self._no_selection.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._stack.addWidget(self._no_selection)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self._stack)
        # Tall enough for a few templates and the answer overlay's fields without scrolling.
        scroll.setMinimumHeight(_PAGE_MIN_HEIGHT)
        roles.addWidget(scroll, 3)
        explain = QVBoxLayout()
        self._roles_title = QLabel()
        bold = self._roles_title.font()
        bold.setBold(True)
        self._roles_title.setFont(bold)
        explain.addWidget(self._roles_title)
        self._roles_text = QLabel()
        self._roles_text.setTextFormat(Qt.TextFormat.MarkdownText)
        self._roles_text.setWordWrap(True)
        self._roles_text.linkActivated.connect(self._on_link)
        explain.addWidget(self._roles_text)
        explain.addStretch(1)
        roles.addLayout(explain, 1)
        row.addWidget(self._roles_box, 5)
        return row

    def _threshold_area(self) -> QScrollArea:
        """The flat thresholds, grouped into sections, two columns of them."""
        fields = {f.key: f for f in schema_from_model(WordMasterySettings)}
        sections = {section.id: section for section in SECTIONS}
        holder = QWidget()
        columns = QHBoxLayout(holder)
        columns.setContentsMargins(0, 0, 6, 0)
        columns.setSpacing(12)
        for ids in _COLUMNS:
            column = QVBoxLayout()
            column.setSpacing(12)
            for section_id in ids:
                box, blurb = self._section_box(sections[section_id].rows, fields)
                self._sections[section_id] = (box, blurb)
                column.addWidget(box)
            column.addStretch(1)
            columns.addLayout(column, 1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(holder)
        return scroll

    def _section_box(
        self, rows: tuple[SettingRow, ...], fields: dict[str, ConfigField]
    ) -> tuple[QGroupBox, QLabel]:
        """One titled section: its blurb, then a label | control grid."""
        box = QGroupBox()
        layout = QVBoxLayout(box)
        blurb = hint_label(self, "")
        layout.addWidget(blurb)
        grid = QGridLayout()
        grid.setColumnStretch(0, 1)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)
        for index, row in enumerate(rows):
            field = fields[row.key]
            control = _SettingControl(
                row,
                field,
                self._section.get(row.key, field.default),
                self._show_setting,
            )
            self._controls[row.key] = control
            grid.addWidget(control.label, index, 0)
            grid.addWidget(control.widget, index, 1, Qt.AlignmentFlag.AlignRight)
        layout.addLayout(grid)
        return box, blurb

    # --- language and help ------------------------------------------------------------
    def _retranslate(self) -> None:
        """Every string the dialog shows, in the chosen language."""
        text = self._book.text(self._language)
        ui = text.ui
        self.setWindowTitle(ui["window_title"])
        self._title.setText(ui["heading"])
        self._intro.setText(ui["intro"])
        self._glossary_button.setText(ui["glossary_button"])
        self._language_label.setText(ui["language"])
        self._types_box.setTitle(ui["note_types"])
        self._types_hint.setText(ui["note_types_hint"])
        self._roles_box.setTitle(ui["templates"])
        self._roles_title.setText(ui["roles_title"])
        self._roles_text.setText(ui["roles"])
        self._no_selection.setText(ui["no_note_type"])
        self._picker.set_texts(
            PickerTexts(
                placeholder=ui["note_types_search"],
                add=ui["note_types_add"],
                empty=ui["note_types_empty"],
                missing_suffix=ui["missing_suffix"],
                missing_tip=ui["note_types_missing_tip"],
                remove_tip=ui["note_types_remove"],
            )
        )
        for editor in self._editors.values():
            editor.retranslate(text)
        for name, overlay in self._overlay_editors.items():
            overlay.retranslate(text)
            self._refresh_checks(name)
        for section_id, (box, blurb) in self._sections.items():
            title, description = text.sections[section_id]
            box.setTitle(title.replace("&", "&&"))  # a lone "&" is a mnemonic marker
            blurb.setText(description)
        for control in self._controls.values():
            control.retranslate(text)
        self._help.set_language(self._language)

    def _on_language(self, language: str) -> None:
        """Switch Omnia to ``language`` (this switch mirrors the settings header's)."""
        try:
            self._language_store.choose(language)
        # The choice is a convenience: a config write that fails must not stop the reading.
        except Exception:
            logger.exception("word_mastery: could not remember the interface language")
        self.relanguage()

    def relanguage(self) -> None:
        """Redraw the dialog in Omnia's current language."""
        self._language = i18n.language()
        for code, button in self._language_buttons.items():
            button.setChecked(code == self._language)
        localize_buttons(self._buttons)
        self._retranslate()

    def _show_setting(self, key: str) -> None:
        self._help.open_page(SETTING_SCHEME, key)

    def _on_link(self, href: str) -> None:
        url = QUrl(href)
        if url.scheme() in (SETTING_SCHEME, TERM_SCHEME):
            self._help.open_page(url.scheme(), url.path())

    def _facts(self, key: str, language: str) -> str:
        control = self._controls.get(key)
        return control.facts(self._book.text(language)) if control else ""

    # --- note types -------------------------------------------------------------------
    def _chosen_on_open(self) -> list[str]:
        """The note types listed when the dialog opens: every enabled stored entry."""
        return [name for name in self._names if self._map.is_enabled(name)]

    def _on_note_type_changed(self, name: Optional[str]) -> None:
        if name is None:
            self._stack.setCurrentWidget(self._no_selection)
            return
        if name not in self._editors:
            self._stack.addWidget(self._note_type_page(name))
        self._stack.setCurrentWidget(self._editors[name].parentWidget())

    def _note_type_page(self, name: str) -> QWidget:
        """The templates' roles, then the answer overlay, of one note type."""
        templates = self._templates_of(name)
        spec = self._map.overlay(name)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        editor = _RolesEditor(
            self._assigned(name, templates),
            set(templates),
            self._map.formats(name),
            self._on_link,
            page,
            overlay=spec,
            on_change=lambda: self._refresh_checks(name),
        )
        overlay = OverlayEditor(
            self._fields_of(name),
            spec,
            self._on_link,
            lambda: self._refresh_checks(name),
            page,
        )
        layout.addWidget(editor)
        layout.addWidget(overlay)
        layout.addStretch(1)
        self._editors[name] = editor
        self._overlay_editors[name] = overlay
        text = self._book.text(self._language)
        editor.retranslate(text)
        overlay.retranslate(text)
        self._refresh_checks(name)
        return page

    def _refresh_checks(self, name: str) -> None:
        """Re-run ``name``'s setup check on what its controls show now."""
        overlay = self._overlay_editors.get(name)
        if overlay is not None:
            overlay.show_checks(self._checks_of(name), self._book.text(self._language))

    def _checks_of(self, name: str) -> list[SetupWarning]:
        """``name``'s setup check: on its controls when it was opened, else as stored."""
        editor, overlay = self._editors.get(name), self._overlay_editors.get(name)
        if editor is not None and overlay is not None:
            lists = TemplateRole.to_lists(editor.assigned())
            spec = overlay.spec(editor.overlay_switches())
        else:
            if name in self._map.names():
                roles = self._map.stored_roles(name)
                return self._inspector.check(name, roles, self._map.overlay(name))
            lists = TemplateRole.to_lists(
                self._assigned(name, self._templates_of(name))
            )
            spec = OverlaySpec()
        roles = NoteTypeRoles.of(lists["core"], lists["relation"], lists["truth"])
        return self._inspector.check(name, roles, spec)

    @staticmethod
    def _fields_of(name: str) -> list[str]:
        try:
            return list(anki_compat.note_type_field_names(name))
        except Exception:
            logger.exception("word_mastery: could not read the fields of %r", name)
            return []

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

        if not self._setup_confirmed():
            return
        values: dict[str, Any] = {
            key: control.value() for key, control in self._controls.items()
        }
        values["note_types"] = self._note_types_to_save()
        rejected = self._repo.section_rejects(_PLUGIN_ID, values)
        if rejected:
            showWarning(
                i18n.t(
                    "Omnia: Memory Stages settings not saved — {reason}.",
                    "Omnia: chưa lưu cài đặt Memory Stages — {reason}.",
                    reason=rejected,
                )
            )
            return
        try:
            self._repo.update_section(_PLUGIN_ID, values)
        # Broad at the UI boundary: what a failed write raises depends on the storage backend,
        # and narrowing it would report a failed save as a successful one.
        except Exception as exc:
            logger.exception("word_mastery: could not save settings")
            showWarning(
                i18n.t(
                    "Omnia: could not save the Memory Stages settings.\n\n{error}",
                    "Omnia: không lưu được cài đặt Memory Stages.\n\n{error}",
                    error=i18n.message_of(exc),
                )
            )
            return
        self._help.close()
        self.accept()

    def _setup_confirmed(self) -> bool:
        """Check the chosen note types; ask "Save anyway" or "Go back" only for edited ones.

        A note type added or changed in this dialog session blocks the save on a problem; the
        problems of the others (unchanged since they were last saved) are listed below them
        for information, and never stop a save on their own.
        """
        present, chosen = set(self._in_collection), self._ticked_names()
        edited = self._edited_names()
        found = [
            (name, warning)
            for name in self._names
            if name in present and name in chosen
            for warning in self._checks_of(name)
        ]
        blocking = [(name, w) for name, w in found if name in edited]
        if not blocking:
            return True
        ui = self._book.text(self._language).ui
        lines = [f"• {name}: {w.text(ui)}" for name, w in blocking]
        others = [f"• {name}: {w.text(ui)}" for name, w in found if name not in edited]
        if others:
            lines += ["", ui["save_check_others"], *others]
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(ui["save_check_title"])
        box.setText(ui["save_check_intro"])
        box.setInformativeText("\n".join(lines))
        save = box.addButton(ui["save_anyway"], QMessageBox.ButtonRole.AcceptRole)
        back = box.addButton(ui["go_back"], QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(back)
        box.exec()
        return box.clickedButton() is save

    def _note_types_to_save(self) -> dict[str, Any]:
        """The whole map: what was stored, with only what the user changed written over it.

        An untouched stored entry is not rewritten at all, and adding or removing it alone
        flips only ``enabled`` — so an entry for a note type this collection lacks, or one
        holding keys a newer Omnia added, comes back exactly as it was stored.
        """
        current = NoteTypeMap(self._section.get("note_types"))
        stored = set(current.names())
        chosen = set(self._picker.chosen())
        for name in self._names:
            ticked = name in chosen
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
                    formats=editor.formats() if editor is not None else None,
                )
            )
        return self._with_overlay_changes(current).raw()

    def _with_overlay_changes(self, current: NoteTypeMap) -> NoteTypeMap:
        """``current`` with each opened note type's overlay edit merged onto its entry."""
        chosen = self._ticked_names()
        for name in self._names:
            current = self._overlay_edit(name).merge_onto(
                current, name, enabled=name in chosen
            )
        return current

    def _overlay_edit(self, name: str) -> OverlayEdit:
        """What the user changed of ``name``'s overlay (nothing when its page never opened)."""
        overlay, editor = self._overlay_editors.get(name), self._editors.get(name)
        if overlay is None or editor is None:
            return OverlayEdit()
        return OverlayEdit(overlay.changes(), editor.overlay_changes())

    def _edited_names(self) -> set[str]:
        """The chosen note types added or changed in this dialog session."""
        opened = set(self._chosen_on_open())
        edited = set()
        for name in self._ticked_names():
            editor = self._editors.get(name)
            touched = editor is not None and editor.is_touched
            if name not in opened or touched or not self._overlay_edit(name).is_empty:
                edited.add(name)
        return edited

    def _ticked_names(self) -> set[str]:
        """The note types chosen in the picker now."""
        return set(self._picker.chosen())
