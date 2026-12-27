"""The Add tapes window (:class:`AddTapesWindow`): choose a deck, wait, look, add.

Nothing is in the collection until **Add** on the last page. Closing the window, or going back,
stops the work and deletes the sounds read.
"""

from __future__ import annotations

import threading
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Optional

from aqt.qt import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, message_of, t, tr
from omnia.core.system import anki_compat
from omnia.core.system.native_runtimes.audio_codec.film import FilmCancelledError
from omnia.gui.samples.sample.dictation_notebook.add_tapes.choice import DeckPage
from omnia.gui.samples.sample.dictation_notebook.add_tapes.review import DoubtsPage
from omnia.gui.shell.kit.widgets import hint_label
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (
    TapesDraft,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading import OldTape

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.service import (
        AddTapesService,
    )

logger = get_logger("add_tapes")


class AddTapesWindow(QDialog):
    """Asks for a deck, makes its tapes, shows the doubts, adds them.

    Args:
        service: The running feature.
        parent: The window it opens over.
    """

    def __init__(self, service: AddTapesService, parent: Any) -> None:
        super().__init__(parent)
        self._service = service
        self._stop: Optional[threading.Event] = None
        self._deck = ""
        self._draft: Optional[TapesDraft] = None
        self.setWindowTitle(t("Add tapes", "Thêm băng"))
        self.resize(860, 520)
        self._pages = QStackedWidget(self)
        self.choice = DeckPage(service, self._make, self)
        self.review = DoubtsPage(self._add, self._back, self)
        self._pages.addWidget(self.choice)
        self._pages.addWidget(self._working_page())
        self._pages.addWidget(self.review)
        layout = QVBoxLayout(self)
        layout.addWidget(self._pages)

    # --- the page shown while it works ------------------------------------------------------
    def _working_page(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        self._stage = QLabel(page)
        self._bar = QProgressBar(page)
        stop = QPushButton(t("Stop", "Dừng"), page)
        stop.clicked.connect(lambda: self._cancel())
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(stop)
        layout.addStretch(1)
        layout.addWidget(self._stage)
        layout.addWidget(self._bar)
        layout.addWidget(
            hint_label(
                page,
                t(
                    "You can go on using Anki meanwhile. Nothing is added until you have "
                    "seen what was made.",
                    "Bạn vẫn dùng Anki được trong lúc này. Chưa có gì được thêm cho tới khi "
                    "bạn xem kết quả.",
                ),
            )
        )
        layout.addLayout(row)
        layout.addStretch(1)
        return page

    def _progress(self, stage: Text, done: int, total: int) -> None:
        self._stage.setText(tr(stage))
        self._bar.setRange(0, total)
        self._bar.setValue(done)

    # --- the steps ----------------------------------------------------------------------------
    def _make(self, deck: str, tapes: Sequence[OldTape]) -> None:
        """Make ``tapes``, found in ``deck``."""
        self._deck = deck
        self._pages.setCurrentIndex(1)
        self._stage.setText(t("Starting…", "Đang bắt đầu…"))
        self._bar.setRange(0, 0)
        stop: Optional[threading.Event] = None

        # Each run answers for itself: one that was stopped is no longer this window's.
        def mine() -> bool:
            return stop is not None and self._stop is stop

        def done(draft: TapesDraft) -> None:
            if not mine():
                draft.discard()
                return
            self._stop, self._draft = None, draft
            self.review.show_draft(draft)
            self._pages.setCurrentIndex(2)

        def failed(exc: Exception) -> None:
            if not mine():
                return
            self._stop = None
            self._pages.setCurrentIndex(0)
            if not isinstance(exc, FilmCancelledError):
                logger.warning("add_tapes: could not make the tapes: %s", exc)
                self.choice.say(message_of(exc))

        stop = self._stop = self._service.make(
            tapes,
            on_progress=lambda stage, count, total: (
                self._progress(stage, count, total) if mine() else None
            ),
            on_done=done,
            on_failed=failed,
        )

    def _cancel(self) -> None:
        """Stop the work under way."""
        if self._stop is not None:
            self._stop.set()
            self._stop = None
        self._pages.setCurrentIndex(0)

    def _back(self) -> None:
        """Drop what was made and choose again."""
        self._drop()
        self.choice.look()
        self._pages.setCurrentIndex(0)

    def _drop(self) -> None:
        if self._draft is not None:
            self._draft.discard()
            self._draft = None

    def _add(self) -> None:
        """Add the tapes, then close."""
        if self._draft is None:
            return
        self.review.setEnabled(False)

        def added(count: int) -> None:
            self._drop()
            self.accept()
            anki_compat.show_tooltip(
                t(
                    "Tapes added to “{deck}”: {count}.",
                    "Đã thêm {count} băng vào “{deck}”.",
                    count=count,
                    deck=self._service.notes().deck(self._deck),
                ),
                5000,
            )

        def failed(exc: Exception) -> None:
            logger.exception("add_tapes: could not add the tapes", exc_info=exc)
            self.review.setEnabled(True)
            self.review.say(
                t(
                    "They could not be added: {error}",
                    "Không thêm được: {error}",
                    error=exc,
                )
            )

        self._service.add(self._deck, self.review.chosen(), added, failed)

    def abandon(self) -> None:
        """Close at once, asking nothing: the profile is closing."""
        self._cancel()
        self._drop()
        self.done(0)

    # --- closing --------------------------------------------------------------------------------
    def reject(self) -> None:
        """Close: ask first when tapes made would be lost."""
        if self._draft is not None:
            from aqt.utils import askUser

            if not askUser(
                t(
                    "The tapes made are not added yet. Close and lose them?",
                    "Băng đã tạo chưa được thêm. Đóng và bỏ chúng?",
                ),
                parent=self,
                defaultno=True,
            ):
                return
        self._cancel()
        self._drop()
        super().reject()
