"""The dialog that asks which fields "Regenerate fields…" makes again (:class:`FieldPicker`).

A checklist of the note type's generatable fields, all unticked: remaking a field is provider
spend, so nothing is chosen for the learner. The fields that follow a remade one (a relation
picked from a list, its audio) are remade by the run on their own and need no tick.

Only loaded inside Anki.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Optional

from aqt.qt import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    Qt,
    QVBoxLayout,
)

from omnia.core.language.i18n import t
from omnia.gui.shell.kit.widgets import localize_buttons


class FieldPicker(QDialog):
    """Tick the fields to make again on ``count`` notes of ``note_type``.

    Args:
        parent: The window it opens over.
        note_type: The note type the notes share.
        fields: Its generatable fields, in the note type's order.
        count: How many notes the job will run on.
    """

    def __init__(
        self, parent: Any, note_type: str, fields: Sequence[str], count: int
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("Regenerate fields", "Tạo lại field"))
        layout = QVBoxLayout(self)
        intro = QLabel(
            t(
                "Make these fields again on {count} {note_type} note(s), replacing what "
                "they hold. Every field is a request to its provider. It runs in the "
                "background and goes on after a restart.",
                "Tạo lại các field này trên {count} note {note_type}, thay nội dung đang "
                "có. Mỗi field là một yêu cầu tới provider của nó. Chạy nền và tự chạy "
                "tiếp sau khi khởi động lại.",
                count=count,
                note_type=note_type,
            )
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self._list = QListWidget()
        for name in fields:
            item = QListWidgetItem(name)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self._list.addItem(item)
        layout.addWidget(self._list)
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

    @classmethod
    def choose(
        cls, parent: Any, note_type: str, fields: Sequence[str], count: int
    ) -> Optional[list[str]]:
        """Show the dialog; the ticked fields, or ``None`` when it was cancelled."""
        dialog = cls(parent, note_type, fields, count)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        return dialog.chosen()
