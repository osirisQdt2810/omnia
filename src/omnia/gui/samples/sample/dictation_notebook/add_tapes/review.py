"""The last page (:class:`DoubtsPage`): the lines the sound says otherwise.

A ticked line takes the sound's words. All start ticked: heard twice, the model was right each time
on the 200 sounds this was measured on. The learner plays a line to be sure.
"""

from __future__ import annotations

from collections import defaultdict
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

from omnia.core.intelligence.speech.recordings import WavFile
from omnia.core.language.i18n import t, tr
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.widgets import hint_label
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (
    DraftLine,
    TapeDraft,
    TapesDraft,
)


class DoubtsPage(QWidget):
    """The tapes made.

    Args:
        add: Called when the learner adds them.
        back: Called when they go back to choose again.
        parent: The window.
    """

    def __init__(
        self, add: Callable[[], None], back: Callable[[], None], parent: Any
    ) -> None:
        super().__init__(parent)
        self._draft: Optional[TapesDraft] = None
        self._rows: list[tuple[QTreeWidgetItem, TapeDraft, DraftLine]] = []
        self._summary = hint_label(self, "")
        self._list = QTreeWidget(self)
        self._list.setRootIsDecorated(False)
        self._list.setHeaderLabels(
            [
                t("Tape", "Băng"),
                t("Your note says", "Note của bạn viết"),
                t("The sound says", "Âm thanh nói"),
            ]
        )
        header, mode = self._list.header(), QHeaderView.ResizeMode
        # The two texts are there to be held against each other: each has half of the room.
        for column, how in (
            (0, mode.ResizeToContents),
            (1, mode.Stretch),
            (2, mode.Stretch),
        ):
            header.setSectionResizeMode(column, how)
        self._list.setWordWrap(True)
        self._list.itemDoubleClicked.connect(lambda _item, _column: self._play())
        self._listen = QPushButton(t("Play the line", "Phát câu này"), self)
        self._listen.clicked.connect(lambda: self._play())
        self._all = QPushButton(t("Tick all", "Chọn hết"), self)
        self._all.clicked.connect(lambda: self._tick(True))
        self._none = QPushButton(t("Tick none", "Bỏ chọn hết"), self)
        self._none.clicked.connect(lambda: self._tick(False))
        again = QPushButton(t("Back", "Quay lại"), self)
        again.clicked.connect(lambda: back())
        self._add = QPushButton(self)
        self._add.setDefault(True)
        self._add.clicked.connect(lambda: add())
        row = QHBoxLayout()
        for button in (self._listen, self._all, self._none):
            row.addWidget(button)
        row.addStretch(1)
        row.addWidget(again)
        row.addWidget(self._add)
        layout = QVBoxLayout(self)
        layout.addWidget(self._summary)
        layout.addWidget(self._list, 1)
        layout.addLayout(row)

    def show_draft(self, draft: TapesDraft) -> None:
        """List ``draft``'s doubtful lines, each ticked."""
        self.setEnabled(True)
        self._draft, self._rows = draft, []
        self._list.clear()
        for tape in draft.ready:
            for line in tape.doubts:
                item = QTreeWidgetItem(
                    [f"{tape.old.name}  {line.letter}", line.text, line.heard]
                )
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(0, Qt.CheckState.Checked)
                for column in (1, 2):
                    item.setToolTip(column, item.text(column))
                self._list.addTopLevelItem(item)
                self._rows.append((item, tape, line))
        for widget in (self._list, self._listen, self._all, self._none):
            widget.setVisible(bool(self._rows))
        self._summary.setText(self.told(draft))
        ready = len(draft.ready)
        self._add.setEnabled(bool(ready))
        self._add.setText(t("Add tapes: {count}", "Thêm {count} băng", count=ready))

    @staticmethod
    def told(draft: TapesDraft) -> str:
        """How it went, in the learner's language."""
        doubts = sum(len(tape.doubts) for tape in draft.ready)
        parts = [
            t(
                "Tapes ready: {ready}. Lines that differ from the sound: {doubts}.",
                "Băng đã sẵn sàng: {ready}. Số câu khác với âm thanh: {doubts}.",
                ready=len(draft.ready),
                doubts=doubts,
            )
        ]
        if doubts:
            parts.append(
                t(
                    "A ticked line takes the sound's words. Play one to be sure.",
                    "Câu được chọn sẽ lấy lời của âm thanh. Hãy phát thử để chắc chắn.",
                )
            )
        parts += [tr(remark) for remark in draft.remarks]
        left = [tape for tape in draft.tapes if tape.problem is not None]
        parts += [
            t(
                "Left out: {name}, {why}.",
                "Bỏ qua: {name}, {why}.",
                name=tape.old.name or tape.old.slug,
                why=tr(tape.problem) if tape.problem else "",
            )
            for tape in left[:5]
        ]
        if len(left) > 5:
            parts.append(
                t("And {count} more.", "Và {count} băng khác.", count=len(left) - 5)
            )
        return "\n".join(parts)

    def chosen(self) -> list[TapeDraft]:
        """The tapes to add, with the sound's words where the learner ticked them."""
        taken: dict[int, list[str]] = defaultdict(list)
        for item, tape, line in self._rows:
            if item.checkState(0) == Qt.CheckState.Checked:
                taken[tape.old.note_id].append(line.letter)
        ready = self._draft.ready if self._draft else []
        return [tape.taking(taken[tape.old.note_id]) for tape in ready]

    def say(self, message: str) -> None:
        """Show ``message`` over the list."""
        self._summary.setText(message)

    def _tick(self, on: bool) -> None:
        state = Qt.CheckState.Checked if on else Qt.CheckState.Unchecked
        for item, _tape, _line in self._rows:
            item.setCheckState(0, state)

    def _play(self) -> None:
        """Play the selected line, as the card will."""
        chosen = self._list.currentItem() or (self._rows[0][0] if self._rows else None)
        for item, tape, line in self._rows:
            if item is chosen and self._draft is not None:
                sound = WavFile(self._draft.sound_of(tape))
                anki_compat.play_audio(sound.between(line.start, line.end), "wav")
