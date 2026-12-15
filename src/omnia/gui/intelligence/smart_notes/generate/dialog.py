"""The dialog behind the Browser's "Generate Smart Fields…" (:class:`GenerateDialog`).

A checklist of the generatable fields, all ticked (every enabled rule, as a generate always
made), and the overwrite choice as Smart Notes defines it: fill empty fields only, or overwrite
under one of the "When overwriting, replace" scopes. It starts on the settings' own answer
(Regenerate when batching, then its scope), so a learner who never touches it gets what their
options say.

Only loaded inside Anki.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Optional

from aqt.qt import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    Qt,
    QVBoxLayout,
)

from omnia.core.language.i18n import Text, t, tr
from omnia.gui.shell.kit.widgets import localize_buttons
from omnia.plugins.intelligence.smart_notes.generation.browser import NO_OVERWRITE
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    ALWAYS,
    NOT_OURS,
    OURS_ONLY,
)

#: The overwrite choices, in the order shown.
_OVERWRITE_CHOICES: tuple[tuple[str, Text], ...] = (
    (
        NO_OVERWRITE,
        Text(
            "Don't overwrite — fill empty fields only",
            "Không ghi đè — chỉ điền field còn trống",
        ),
    ),
    (
        OURS_ONLY,
        Text(
            "Overwrite only what Omnia generated (and you have not edited)",
            "Chỉ ghi đè thứ Omnia đã tạo (và bạn chưa sửa)",
        ),
    ),
    (
        NOT_OURS,
        Text(
            "Overwrite only what Omnia did NOT generate",
            "Chỉ ghi đè thứ Omnia KHÔNG tạo",
        ),
    ),
    (ALWAYS, Text("Overwrite anything", "Ghi đè mọi thứ")),
)


class GenerateDialog(QDialog):
    """Pick the fields to make on ``count`` notes, and whether to overwrite.

    Args:
        parent: The window it opens over.
        fields: The generatable fields of the notes' types, in order.
        count: How many notes the job will run on.
        overwrite: The overwrite choice it starts on.
    """

    def __init__(
        self, parent: Any, fields: Sequence[str], count: int, overwrite: str
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("Generate Smart Fields", "Tạo field thông minh"))
        layout = QVBoxLayout(self)
        intro = QLabel(
            t(
                "Generate the ticked fields on {count} note(s). Every field made is a request "
                "to its provider. It runs in the background, a chunk of notes at a time, and goes on "
                "after a restart; its progress and Stop are on the Smart Notes card.",
                "Tạo các field được tick trên {count} note. Mỗi field được tạo là một yêu cầu "
                "tới provider của nó. Chạy nền, mỗi lần một nhóm note, và tự chạy tiếp sau khi khởi "
                "động lại; tiến độ và nút Dừng nằm trên thẻ Smart Notes.",
                count=count,
            )
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self._list = QListWidget()
        for name in fields:
            item = QListWidgetItem(name)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            self._list.addItem(item)
        layout.addWidget(self._list)
        self._overwrite = QComboBox()
        for value, label in _OVERWRITE_CHOICES:
            self._overwrite.addItem(tr(label), value)
        known = [value for value, _label in _OVERWRITE_CHOICES]
        # An unrecognised scope overwrites anything (``may_overwrite``), so it starts there.
        self._overwrite.setCurrentIndex(
            known.index(overwrite) if overwrite in known else known.index(ALWAYS)
        )
        layout.addWidget(self._overwrite)
        buttons = localize_buttons(
            QDialogButtonBox(
                QDialogButtonBox.StandardButton.Ok
                | QDialogButtonBox.StandardButton.Cancel
            )
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def chosen(self) -> list[str]:
        """The ticked fields, in the list's order."""
        return [
            self._list.item(row).text()
            for row in range(self._list.count())
            if self._list.item(row).checkState() == Qt.CheckState.Checked
        ]

    def overwrite(self) -> str:
        """The overwrite choice picked."""
        return str(self._overwrite.currentData())

    @classmethod
    def choose(
        cls, parent: Any, fields: Sequence[str], count: int, overwrite: str
    ) -> Optional[tuple[list[str], str]]:
        """Show the dialog; ``(fields, overwrite)``, or ``None`` when it was cancelled or
        nothing was ticked."""
        dialog = cls(parent, fields, count, overwrite)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        chosen = dialog.chosen()
        return (chosen, dialog.overwrite()) if chosen else None
