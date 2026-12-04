"""The Sample Library's Note type features tab: one sample's features, per note type (ADR-040).

For each feature the selected sample declares: its name, description and **Details →** (its
guide), the note types it can run on with each one's entry
(:class:`~omnia.gui.settings.controls.note_type_map_editor.NoteTypeMapEditor`), the settings
that are the same on every note type, and **Save**. What is listed and what Save writes are
decided by :class:`~omnia.gui.sample_library.feature_settings.FeatureSettings`; this module
only draws it and reads it back.
"""

from __future__ import annotations

import html
from collections.abc import Callable, Sequence
from typing import Optional

from aqt.qt import (  # type: ignore[attr-defined]
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from omnia.core.i18n import Text, t, tr
from omnia.gui.sample_library.feature_settings import FeatureSettings
from omnia.gui.settings.config_form import ConfigFieldEditor
from omnia.gui.settings.controls.note_type_map_editor import NoteTypeMapEditor
from omnia.gui.widgets import hint_label
from omnia.plugins.sample_library.features import SampleFeature

#: Shown on the tab of a sample that declares no feature.
NONE_DECLARED = Text(
    "This sample brings no note type features.",
    "Mẫu này không kèm tính năng nào cho note type.",
)


class _FeatureBox(QGroupBox):
    """One feature: what it is, where it runs, its shared settings, and Save."""

    def __init__(
        self,
        settings: FeatureSettings,
        *,
        note_types: Sequence[str],
        fields_of: Callable[[str], Sequence[str]],
        on_guide: Callable[[type[SampleFeature]], None],
        on_saved: Callable[[], None],
    ) -> None:
        feature = settings.feature
        super().__init__(feature.name)
        self._settings = settings
        self._on_saved = on_saved
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        about = QHBoxLayout()
        about.addWidget(hint_label(self, tr(feature.description)), 1)
        if feature.guide:
            details = QPushButton(t("Details →", "Chi tiết →"))
            details.clicked.connect(lambda: on_guide(feature))
            about.addWidget(details)
        layout.addLayout(about)

        self._map = NoteTypeMapEditor(
            settings.entry_fields,
            settings.rows(),
            available=note_types,
            fields_of=fields_of,
            new_row=lambda name: settings.new_row(fields_of(name)),
        )
        layout.addWidget(self._map)

        self._editors: dict[str, ConfigFieldEditor] = {}
        if settings.form_fields:
            heading = t("For every note type", "Cho mọi note type")
            layout.addWidget(QLabel(f"<b>{html.escape(heading)}</b>"))
            form = QFormLayout()
            form.setSpacing(10)
            values = settings.values()
            for field in settings.form_fields:
                editor = ConfigFieldEditor(field, values.get(field.key))
                self._editors[field.key] = editor
                label = QLabel(tr(field.label))
                if field.help:
                    label.setToolTip(tr(field.help))
                    editor.widget.setToolTip(tr(field.help))
                form.addRow(label, editor.widget)
            layout.addLayout(form)

        bottom = QHBoxLayout()
        self._status = QLabel("")
        bottom.addWidget(self._status, 1)
        save = QPushButton(t("Save", "Lưu"))
        save.clicked.connect(self._save)
        bottom.addWidget(save)
        layout.addLayout(bottom)

    def _save(self) -> None:
        form = {key: editor.value() for key, editor in self._editors.items()}
        # Broad at the UI boundary: what a failed config write raises depends on the storage
        # backend, and the learner must see that nothing was saved.
        try:
            error = self._settings.save(form, self._map.values(), self._map.removed())
        except Exception as exc:
            error = t("Not saved — {reason}.", "Chưa lưu — {reason}.", reason=exc)
        if error:
            self._status.setText(error)
            return
        self._on_saved()


class SampleFeaturesPanel(QScrollArea):
    """Every feature one sample declares, each in its own box (or a line saying there is none)."""

    def __init__(
        self,
        settings: Sequence[FeatureSettings],
        *,
        note_types: Sequence[str],
        fields_of: Callable[[str], Sequence[str]],
        on_guide: Callable[[type[SampleFeature]], None],
        on_saved: Callable[[], None],
        parent: Optional[QWidget] = None,
    ) -> None:
        """Build the tab.

        Args:
            settings: One per feature the sample declares and this build has.
            note_types: The collection's note types (what a feature can be added to).
            fields_of: A note type's field names, for the field pickers.
            on_guide: Opens a feature's guide (its Details button).
            on_saved: Called after a save wrote something; the library restarts its features
                and redraws this tab from what is stored now.
            parent: Parent widget.
        """
        super().__init__(parent)
        self.setWidgetResizable(True)
        body = QWidget()
        column = QVBoxLayout(body)
        column.setContentsMargins(0, 4, 8, 4)
        column.setSpacing(12)
        for one in settings:
            column.addWidget(
                _FeatureBox(
                    one,
                    note_types=note_types,
                    fields_of=fields_of,
                    on_guide=on_guide,
                    on_saved=on_saved,
                )
            )
        if not settings:
            column.addWidget(hint_label(body, tr(NONE_DECLARED)))
        column.addStretch(1)
        self.setWidget(body)
