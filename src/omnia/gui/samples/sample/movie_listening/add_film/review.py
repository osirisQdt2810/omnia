"""The last page (:class:`ReviewPage`): every scene, what the sound check found, and a tick.

A scene that failed starts unticked and says why; the learner may still tick it. A line with
something against it is listed under its scene, and the card marks it too once added.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from aqt.qt import (
    QHBoxLayout,
    QHeaderView,
    QPushButton,
    Qt,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from omnia.core.language.i18n import t, tr
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.widgets import hint_label
from omnia.plugins.samples.sample.movie_listening.add_film.lines import clock
from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (
    DraftScene,
    FilmDraft,
)


class ReviewPage(QWidget):
    """The scenes made.

    Args:
        add: Called when the learner adds the ticked scenes.
        back: Called when they go back to choose again.
        parent: The window.
    """

    def __init__(
        self, add: Callable[[], None], back: Callable[[], None], parent: Any
    ) -> None:
        super().__init__(parent)
        self._draft: Optional[FilmDraft] = None
        self._rows: list[tuple[QTreeWidgetItem, DraftScene]] = []
        self._summary = hint_label(self, "")
        self._list = QTreeWidget(self)
        self._list.setHeaderLabels(
            [
                t("Scene", "Cảnh"),
                t("Length", "Dài"),
                t("First line", "Câu đầu"),
                t("Sound check", "Kiểm tra âm thanh"),
            ]
        )
        header = self._list.header()
        for column in (0, 1):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        self._list.setColumnWidth(2, 220)
        self._list.setWordWrap(True)
        self._list.itemChanged.connect(lambda _item, _column: self._count())
        self._list.itemDoubleClicked.connect(lambda _item, _column: self._play())
        play = QPushButton(t("Play the clip", "Phát đoạn phim"), self)
        play.clicked.connect(lambda: self._play())
        again = QPushButton(t("Back", "Quay lại"), self)
        again.clicked.connect(lambda: back())
        self._add = QPushButton(self)
        self._add.setDefault(True)
        self._add.clicked.connect(lambda: add())
        row = QHBoxLayout()
        row.addWidget(play)
        row.addStretch(1)
        row.addWidget(again)
        row.addWidget(self._add)
        layout = QVBoxLayout(self)
        layout.addWidget(self._summary)
        layout.addWidget(self._list, 1)
        layout.addLayout(row)

    def show_draft(self, draft: FilmDraft) -> None:
        """List ``draft``'s scenes, the good ones ticked."""
        self.setEnabled(True)
        self._draft = draft
        self._rows = []
        self._list.blockSignals(True)
        self._list.clear()
        for made in draft.scenes:
            item = QTreeWidgetItem(
                [
                    f"{made.number}  ·  {clock(made.scene.start, tenths=False)}",
                    clock(made.scene.length, tenths=False),
                    made.scene.lines[0].text,
                    self._verdict(made),
                ]
            )
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            state = Qt.CheckState.Checked if made.offered else Qt.CheckState.Unchecked
            item.setCheckState(0, state)
            for column in (2, 3):
                item.setToolTip(column, item.text(column))
            for line, what in sorted(made.report.by_line().items()):
                item.addChild(
                    QTreeWidgetItem(
                        ["", "", made.scene.lines[line].text, "⚠ " + tr(what)]
                    )
                )
            self._list.addTopLevelItem(item)
            item.setExpanded(made.report.flagged)
            self._rows.append((item, made))
        self._list.blockSignals(False)
        self.say("\n".join(tr(remark) for remark in draft.remarks))
        self._count()

    def chosen(self) -> list[DraftScene]:
        """The scenes ticked, in film order."""
        return [
            made
            for item, made in self._rows
            if item.checkState(0) == Qt.CheckState.Checked
        ]

    def say(self, message: str) -> None:
        """Show ``message`` above the list, after what the list is."""
        draft = self._draft
        if draft is None:
            return
        failed = sum(1 for made in draft.scenes if made.report.failed)
        summary = t(
            "Scenes: {count}. Failed the sound check: {failed} (left out unless you tick "
            "them). Look at the lines marked ⚠; you can correct any line after adding.",
            "Số cảnh: {count}. Không qua kiểm tra âm thanh: {failed} (bỏ ra, trừ khi bạn đánh "
            "dấu). Hãy xem các câu có dấu ⚠; bạn sửa được mọi câu sau khi thêm.",
            count=len(draft.scenes),
            failed=failed,
        )
        self._summary.setText("\n".join(part for part in (summary, message) if part))

    @staticmethod
    def _verdict(made: DraftScene) -> str:
        reasons = "; ".join(tr(reason) for reason in made.reasons)
        lines = len(made.report.by_line())
        if made.report.failed:
            return "✗ " + reasons
        if reasons:
            return "⚠ " + reasons
        if lines:
            return "⚠ " + t(
                "lines to look at: {count}", "số câu cần xem lại: {count}", count=lines
            )
        return "✓"

    def _count(self) -> None:
        chosen = self.chosen()
        self._add.setEnabled(bool(chosen))
        self._add.setText(
            t(
                "Add scenes: {count} ({size} MB)",
                "Thêm cảnh: {count} ({size} MB)",
                count=len(chosen),
                size=round(FilmDraft.weight(chosen), 1),
            )
        )

    def _play(self) -> None:
        """Open the selected scene's clip in the computer's own player."""
        item = self._list.currentItem()
        for row, made in self._rows:
            if item is not None and (item is row or item.parent() is row):
                anki_compat.open_local_path(made.clip)
