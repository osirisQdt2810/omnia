"""Complete older scenes (:class:`CompletingWindow`): what is missing, what it takes, and Start."""

from __future__ import annotations

import threading
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Optional

from aqt.qt import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, t, tr
from omnia.gui.shell.kit.widgets import hint_label
from omnia.plugins.samples.sample.movie_listening.scene.writing import QuestionWriter

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.movie_listening.quiz.completing import (
        Completed,
        CompletingService,
        OlderScene,
    )

logger = get_logger("scene_quiz")


class CompletingWindow(QDialog):
    """Says what older scenes lack, writes it, and says how it went.

    Args:
        service: Finds, writes and saves.
        parent: The window it opens over.
    """

    def __init__(self, service: CompletingService, parent: Any) -> None:
        super().__init__(parent)
        self._service = service
        self._scenes: Sequence[OlderScene] = service.lacking()
        self._stop: Optional[threading.Event] = None
        self.setWindowTitle(t("Complete older scenes", "Bổ sung cảnh cũ"))
        self.setMinimumWidth(520)
        said = [scene for scene in self._scenes if "IPA" in scene.lacks]
        asked = [scene for scene in self._scenes if scene.asks]
        layout = QVBoxLayout(self)
        self._lead = QLabel(self._what(), self)
        self._lead.setWordWrap(True)
        layout.addWidget(self._lead)
        self.ipa = QCheckBox(
            t(
                "IPA under each line (scenes: {count}). From a dictionary, at once",
                "IPA dưới mỗi câu ({count} cảnh). Lấy từ từ điển, có ngay",
                count=len(said),
            ),
            self,
        )
        self.questions = QCheckBox(
            t(
                "Questions for Quiz, and one to open Chat with (scenes: {count}). Requests to "
                "your text model: about {requests}",
                "Câu hỏi cho Quiz, và câu mở đầu cho Chat ({count} cảnh). Số lượt gọi model văn "
                "bản: khoảng {requests}",
                count=len(asked),
                requests=self.requests(asked),
            ),
            self,
        )
        problem = service.no_model(asked) if asked else ""
        self.ipa.setChecked(bool(said))
        self.questions.setChecked(bool(asked) and not problem)
        self.questions.setEnabled(not problem)
        for box, wanted in ((self.ipa, said), (self.questions, asked)):
            box.setVisible(bool(wanted))
            box.toggled.connect(lambda _on: self._refresh())
            layout.addWidget(box)
        self._note = hint_label(
            self,
            problem
            or t(
                "Only empty fields are filled. Your lines, your corrections and your reviews "
                "stay as they are, and one Undo takes it back.",
                "Chỉ điền các field còn trống. Lời thoại, chỗ bạn đã sửa và lịch ôn giữ nguyên, "
                "và một lần Undo là hoàn tác hết.",
            ),
        )
        layout.addWidget(self._note)
        self._bar = QProgressBar(self)
        self._bar.setVisible(False)
        layout.addWidget(self._bar)
        row = QHBoxLayout()
        row.addStretch(1)
        self.close_button = QPushButton(t("Close", "Đóng"), self)
        self.close_button.clicked.connect(lambda: self.reject())
        self.start_button = QPushButton(t("Start", "Bắt đầu"), self)
        self.start_button.setDefault(True)
        self.start_button.clicked.connect(lambda: self._press())
        row.addWidget(self.close_button)
        row.addWidget(self.start_button)
        layout.addLayout(row)
        self._refresh()

    @staticmethod
    def requests(scenes: Sequence[OlderScene]) -> int:
        """About how many requests the questions of ``scenes`` take: a film's go together."""
        films: dict[tuple[str, str], int] = {}
        for scene in scenes:
            films[scene.note_type, scene.film] = (
                films.get((scene.note_type, scene.film), 0) + 1
            )
        return sum(-(-count // QuestionWriter.BATCH) for count in films.values())

    def _what(self) -> str:
        if not self._scenes:
            return t(
                "Every scene has what the card can show. There is nothing to do.",
                "Mọi cảnh đã có đủ những gì thẻ cần. Không có gì phải làm.",
            )
        return t(
            "Scenes you added before can get what the card shows now. Choose what to add:",
            "Các cảnh bạn thêm từ trước có thể có thêm những gì thẻ hiện nay hiển thị. Hãy "
            "chọn phần cần thêm:",
        )

    def _refresh(self) -> None:
        """Start only when something is ticked."""
        self.start_button.setVisible(bool(self._scenes))
        self.start_button.setEnabled(
            self._stop is not None or self.ipa.isChecked() or self.questions.isChecked()
        )

    # --- the work ------------------------------------------------------------------------------
    def _press(self) -> None:
        """Start, or Stop while it works."""
        if self._stop is not None:
            self._stop.set()
            self.start_button.setEnabled(False)
            self._lead.setText(
                t(
                    "Stopping after this request…",
                    "Đang dừng sau lượt gọi này…",
                )
            )
            return
        for box in (self.ipa, self.questions):
            box.setEnabled(False)
        self._bar.setVisible(True)
        self._bar.setRange(0, 0)
        self.start_button.setText(t("Stop", "Dừng"))
        self._stop = self._service.start(
            self._scenes,
            ipa=self.ipa.isChecked(),
            questions=self.questions.isChecked(),
            on_progress=self._progress,
            on_done=self._done,
            on_failed=self._failed,
        )

    def _progress(self, stage: Text, done: int, total: int) -> None:
        if self._stop is None or self._stop.is_set():
            return
        self._lead.setText(tr(stage))
        self._bar.setRange(0, total)
        self._bar.setValue(done)

    def _done(self, done: Completed) -> None:
        self._end(self.told(done))

    def _failed(self, exc: Exception) -> None:
        logger.exception("scene_quiz: could not complete the scenes", exc_info=exc)
        self._end(
            t("They could not be saved: {error}", "Không lưu được: {error}", error=exc)
        )

    def _end(self, said: str) -> None:
        """Say how it went; what is left stands ready for the next time."""
        if self._stop is None:
            return  # the window was closed
        self._stop = None
        self._lead.setText(said)
        self._bar.setVisible(False)
        self._note.setVisible(False)
        for box in (self.ipa, self.questions):
            box.setVisible(False)
        self.start_button.setVisible(False)

    @staticmethod
    def told(done: Completed) -> str:
        """How it went, in the learner's language."""
        parts = [
            t(
                "Scenes completed: {count}.",
                "Số cảnh đã bổ sung: {count}.",
                count=len(done.values),
            )
        ]
        if done.without:
            parts.append(
                t(
                    "{count} got no questions: none the model wrote were good enough. Try "
                    "again, or choose a stronger model in Scene Quiz.",
                    "{count} cảnh chưa có câu hỏi: model chưa viết được câu nào đủ tốt. Hãy "
                    "thử lại, hoặc chọn model mạnh hơn trong Scene Quiz.",
                    count=done.without,
                )
            )
        if done.problem:
            parts.append(
                t(
                    "It ended early: {error}",
                    "Kết thúc sớm: {error}",
                    error=done.problem,
                )
            )
        return "\n".join(parts)

    # --- closing -------------------------------------------------------------------------------
    def reject(self) -> None:
        """Close: work under way stops, and what is ready is saved."""
        if self._stop is not None:
            self._stop.set()
            self._stop = None
        super().reject()
