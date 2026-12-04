"""The answer-overlay part of the Memory Stages dialog: one note type's fields and its check.

Two pieces, kept out of :mod:`.dialog` so it stays about note types, roles and thresholds:

* :class:`OverlayEditor` — the widget under a note type's card templates: the overlay switch,
  the answer field and answer mode, the cue / cue phrases / choices / group / distinct field
  pickers, and the list of what the setup check found.
* :class:`SetupInspector` — reads what the check needs from the collection (the note type's
  fields and fronts, a sample of its notes, which card types Auto Flip grades), once per note
  type, and runs :class:`~omnia.plugins.word_mastery.domain.setup_checks.SetupChecks`.

A field the stored settings name but the note type no longer has stays selectable, marked, so
saving never silently drops it (CONVENTIONS: keep what you could read but not use).
"""

from __future__ import annotations

import html
from collections.abc import Callable, Mapping
from typing import Any, Optional

from aqt.qt import (  # type: ignore[attr-defined]
    QCheckBox,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QLabel,
    Qt,
    QVBoxLayout,
    QWidget,
)

from omnia.core import anki_compat
from omnia.core.logging import get_logger
from omnia.gui.settings.controls.field_choices import UNSET_LABEL, FieldChoices
from omnia.gui.settings.controls.field_combos import NoteFieldCombo
from omnia.gui.widgets import hint_label
from omnia.gui.word_mastery.help_content import SETTING_SCHEME, HelpText
from omnia.plugins.word_mastery.domain.logic import NoteTypeRoles
from omnia.plugins.word_mastery.domain.overlay_settings import (
    ANSWER_FIELD,
    ANSWER_MODE,
    CHOICES_FIELD,
    CUE_FIELD,
    CUE_PHRASES_FIELD,
    DISTINCT_FIELD,
    GROUP_FIELD,
    MODE_SAY,
    MODE_TYPE,
    OVERLAY,
    OverlaySpec,
)
from omnia.plugins.word_mastery.domain.setup_checks import (
    AutoFlipDecks,
    NoteTypeModel,
    SetupChecks,
    SetupWarning,
    TemplateFront,
)

logger = get_logger("word_mastery")

#: How many notes the setup check reads per note type (a random sample).
SAMPLE_SIZE = 300
_AUTO_FLIP = "auto_flip"
_COMBO_CHARS = 14
# The "(none)" entry of each field picker: the ui key of its text.
_NONE_TEXT = {
    ANSWER_FIELD: "field_none",
    CUE_FIELD: "cue_auto",
    CUE_PHRASES_FIELD: "cue_phrases_auto",
    CHOICES_FIELD: "choices_auto",
    GROUP_FIELD: "group_none",
    DISTINCT_FIELD: "distinct_none",
}
# The answer-mode picker: stored value -> the ui key of its text.
_MODE_TEXT = {MODE_TYPE: "mode_type", MODE_SAY: "mode_say"}


def setting_link(key: str, label: str) -> str:
    """A link-styled label opening ``key``'s help page."""
    return (
        f'<a href="{SETTING_SCHEME}:{key}" style="text-decoration:none">'
        f"{html.escape(label)}&nbsp;ⓘ</a>"
    )


class OverlayEditor(QGroupBox):
    """One note type's overlay switch, field pickers and setup check."""

    def __init__(
        self,
        fields: list[str],
        spec: OverlaySpec,
        on_link: Callable[[str], None],
        on_change: Callable[[], None],
        parent: Optional[QWidget] = None,
    ) -> None:
        """Build the controls.

        Args:
            fields: The note type's fields, in order.
            spec: Its stored overlay settings.
            on_link: Opens a ``setting:`` link in the help window.
            on_change: Called after any control changes (the dialog re-runs the check).
            parent: Parent widget.
        """
        super().__init__(parent)
        self._spec = spec
        self._fields = list(fields)
        layout = QVBoxLayout(self)
        self._hint = hint_label(self, "")
        layout.addWidget(self._hint)
        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        self._labels: dict[str, QLabel] = {}
        self._switch = QCheckBox()
        self._switch.setChecked(spec.switched_on is not False)
        self._switch.toggled.connect(lambda _on: on_change())
        self._add_row(grid, 0, OVERLAY, self._switch, on_link)
        stored = {
            ANSWER_FIELD: spec.answer_field,
            CUE_FIELD: spec.cue_field,
            CUE_PHRASES_FIELD: spec.cue_phrases_field,
            CHOICES_FIELD: spec.choices_field,
            GROUP_FIELD: spec.group_field,
            DISTINCT_FIELD: spec.distinct_field,
        }
        self._combos: dict[str, NoteFieldCombo] = {}
        self._initial: dict[str, str] = {**stored, ANSWER_MODE: spec.answer_mode}
        for key, value in stored.items():
            combo = self._field_combo(value)
            combo.currentIndexChanged.connect(lambda _i: self._changed(on_change))
            self._combos[key] = combo
        # Right under the answer field: how that answer is given.
        self._mode = self._mode_combo(spec.answer_mode)
        self._mode.currentIndexChanged.connect(lambda _i: self._changed(on_change))
        rows: list[tuple[str, QWidget]] = [
            (ANSWER_FIELD, self._combos[ANSWER_FIELD]),
            (ANSWER_MODE, self._mode),
            *(
                (key, combo)
                for key, combo in self._combos.items()
                if key != ANSWER_FIELD
            ),
        ]
        for row, (key, control) in enumerate(rows, start=1):
            self._add_row(grid, row, key, control, on_link)
        layout.addLayout(grid)
        self._grey_out()
        self._checks_title = QLabel()
        bold = self._checks_title.font()
        bold.setBold(True)
        self._checks_title.setFont(bold)
        layout.addWidget(self._checks_title)
        self._checks = QLabel()
        self._checks.setWordWrap(True)
        self._checks.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self._checks)

    def _changed(self, on_change: Callable[[], None]) -> None:
        self._grey_out()
        on_change()

    def _grey_out(self) -> None:
        """Without an answer field there is no overlay: every other setting means nothing."""
        has_answer = bool(self._combos[ANSWER_FIELD].currentData())
        controls: dict[str, QWidget] = {**self._combos, ANSWER_MODE: self._mode}
        for key, control in controls.items():
            if key != ANSWER_FIELD:
                control.setEnabled(has_answer)
                self._labels[key].setEnabled(has_answer)

    def _add_row(
        self,
        grid: QGridLayout,
        row: int,
        key: str,
        control: QWidget,
        on_link: Callable[[str], None],
    ) -> None:
        label = QLabel()
        label.setTextFormat(Qt.TextFormat.RichText)
        label.linkActivated.connect(on_link)
        self._labels[key] = label
        grid.addWidget(label, row, 0)
        grid.addWidget(control, row, 1)

    def _field_combo(self, stored: str) -> NoteFieldCombo:
        """A picker: its blank entry, the note type's fields, then a stored name it lost.

        The shared field picker, so a stale name is kept and marked by the same rule as
        everywhere else (:class:`FieldChoices`). Its blank entry is worded by :meth:`retranslate`
        ("(none)", "Automatic" …), so it is built with a placeholder.
        """
        combo = NoteFieldCombo(self._choices(UNSET_LABEL), stored)
        # A long field name must not widen the whole page past the window.
        combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        combo.setMinimumContentsLength(_COMBO_CHARS)
        return combo

    def _choices(self, blank_label: str) -> FieldChoices:
        """This note type's field entries, with ``blank_label`` for the blank one."""
        return FieldChoices(self._fields, blank_label=blank_label)

    @staticmethod
    def _mode_combo(mode: str) -> QComboBox:
        """The answer-mode picker, on ``mode`` (the spec has already read an unknown as Type)."""
        combo = QComboBox()
        for value in _MODE_TEXT:
            combo.addItem(value, value)
        combo.setCurrentIndex(max(0, combo.findData(mode)))
        return combo

    def retranslate(self, text: HelpText) -> None:
        """Every label in ``text``'s language."""
        ui = text.ui
        self.setTitle(ui["overlay_box"])
        self._hint.setText(ui["overlay_hint"])
        self._checks_title.setText(ui["checks_title"])
        for key, label in self._labels.items():
            label.setText(setting_link(key, text.settings[key].label))
            label.setToolTip(ui["link_tip"])
        for key, combo in self._combos.items():
            combo.relabel(self._choices(ui[_NONE_TEXT[key]]))
        for index in range(self._mode.count()):
            self._mode.setItemText(index, ui[_MODE_TEXT[self._mode.itemData(index)]])

    def show_checks(self, warnings: list[SetupWarning], text: HelpText) -> None:
        """List ``warnings`` (or say there are none) in ``text``'s language."""
        lines = [f"• {w.text(text.ui)}" for w in warnings]
        self._checks.setText("\n".join(lines) if lines else text.ui["checks_none"])

    def spec(self, templates: Mapping[str, bool]) -> OverlaySpec:
        """The overlay settings as the controls show them now."""
        values = self._values()
        changed = self._switch.isChecked() != (self._spec.switched_on is not False)
        return OverlaySpec(
            answer_field=values[ANSWER_FIELD],
            cue_field=values[CUE_FIELD],
            choices_field=values[CHOICES_FIELD],
            cue_phrases_field=values[CUE_PHRASES_FIELD],
            group_field=values[GROUP_FIELD],
            distinct_field=values[DISTINCT_FIELD],
            answer_mode=values[ANSWER_MODE],
            switched_on=self._switch.isChecked() if changed else self._spec.switched_on,
            templates=dict(templates),
        )

    def changes(self) -> dict[str, Any]:
        """Only the keys the user changed, to merge onto the stored entry.

        An answer mode this version does not know shows as Type and is written back only if
        the user picks a mode: untouched, the stored value stays as it is (ADR-010).
        """
        out: dict[str, Any] = {
            key: value
            for key, value in self._values().items()
            if value != self._initial[key]
        }
        if self._switch.isChecked() != (self._spec.switched_on is not False):
            out[OVERLAY] = self._switch.isChecked()
        return out

    def _values(self) -> dict[str, str]:
        """Every picker's current value: field names, and the answer mode."""
        values = {
            key: str(combo.currentData() or "") for key, combo in self._combos.items()
        }
        values[ANSWER_MODE] = str(self._mode.currentData() or MODE_TYPE)
        return values


# The note type, a sample of its notes, its Auto-Flipped card types, and whether Auto Flip
# turns their questions over (not in Semi-auto).
_Loaded = tuple[NoteTypeModel, list[dict[str, str]], frozenset[str], bool]


class SetupInspector:
    """Runs the setup check of a note type, reading the collection once per note type."""

    def __init__(self, repo: Any) -> None:
        """Args: repo: The ``ConfigRepository``, for Auto Flip's switch and deck rows."""
        self._repo = repo
        # Per note type: what was read, or None when it could not be (read once either way).
        self._cache: dict[str, Optional[_Loaded]] = {}

    def check(
        self, name: str, roles: NoteTypeRoles, spec: OverlaySpec
    ) -> list[SetupWarning]:
        """What looks wrong with ``name`` set up with ``roles`` and ``spec``.

        Nothing when the note type cannot be read (it is not in this collection, or the read
        failed — that is logged): a check must never stand between the user and Save.
        """
        if name not in self._cache:
            self._cache[name] = self._read(name)
        loaded = self._cache[name]
        if loaded is None:
            return []
        model, notes, flipped, flips_question = loaded
        typed = [f.name for f in model.fronts if f.asks_typing]
        return SetupChecks(
            model,
            roles.with_default_truth(typed),
            spec,
            notes,
            flipped,
            auto_flips_question=flips_question,
        ).run()

    def _read(self, name: str) -> Optional[_Loaded]:
        try:
            fields = anki_compat.note_type_field_names(name)
            if not fields:
                return None
            sources = anki_compat.note_type_template_sources(name)
            model = NoteTypeModel(
                name,
                tuple(fields),
                tuple(TemplateFront(n, f, b) for n, f, b in sources),
                is_cloze=anki_compat.note_type_is_cloze(name),
            )
            notes = [
                values
                for _nid, values in anki_compat.note_type_field_values(
                    name, fields, limit=SAMPLE_SIZE
                )
            ]
            decks = AutoFlipDecks.from_section(
                self._repo.is_enabled(_AUTO_FLIP), self._repo.raw_section(_AUTO_FLIP)
            )
            flipped = decks.templates(anki_compat.note_type_template_deck_ids(name))
        # Broad at this boundary: a check reads the collection and another plugin's config; any
        # failure there must cost the check, never the dialog.
        except Exception:
            logger.exception(
                "word_mastery: could not read %r for the setup check", name
            )
            return None
        return model, notes, flipped, decks.flips_question
