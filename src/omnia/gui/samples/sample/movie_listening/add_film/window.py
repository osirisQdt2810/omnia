"""The Add a film window (:class:`AddFilmWindow`): choose, wait, look, add.

Nothing is in the collection until **Add** on the last page. Closing the window, or going back,
stops the work and deletes the clips made.
"""

from __future__ import annotations

import threading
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
from omnia.gui.samples.sample.movie_listening.add_film.choices import ChoicePage
from omnia.gui.samples.sample.movie_listening.add_film.review import ReviewPage
from omnia.gui.shell.kit.widgets import hint_label
from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (
    FilmDraft,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.notes import deck_of
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    FilmRequest,
)

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
        AddFilmService,
    )

logger = get_logger("add_film")


class AddFilmWindow(QDialog):
    """Asks for a film, makes its scenes, shows them, adds the ones kept.

    Args:
        service: The running feature.
        parent: The window it opens over.
    """

    def __init__(self, service: AddFilmService, parent: Any) -> None:
        super().__init__(parent)
        self._service = service
        self._stop: Optional[threading.Event] = None
        self._draft: Optional[FilmDraft] = None
        self.setWindowTitle(t("Add a film", "Thêm phim"))
        self.resize(720, 600)
        self._pages = QStackedWidget(self)
        self.choices = ChoicePage(service, self._make, self)
        self.review = ReviewPage(self._add, self._back, self)
        self._pages.addWidget(self.choices)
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
                    "seen the scenes.",
                    "Bạn vẫn dùng Anki được trong lúc này. Chưa có gì được thêm cho tới khi "
                    "bạn xem các cảnh.",
                ),
            )
        )
        layout.addLayout(row)
        layout.addStretch(1)
        return page

    def _progress(self, stage: Text, done: int, total: int) -> None:
        if self._stop is None:
            return
        self._stage.setText(tr(stage))
        self._bar.setRange(0, total)
        self._bar.setValue(done)

    # --- the steps ----------------------------------------------------------------------------
    def _make(self, request: FilmRequest) -> None:
        """Make the scenes of ``request``."""
        self._pages.setCurrentIndex(1)
        self._stage.setText(t("Starting…", "Đang bắt đầu…"))
        self._bar.setRange(0, 0)
        stop: Optional[threading.Event] = None

        # Each run answers for itself: one that was stopped is no longer this window's.
        def mine() -> bool:
            return stop is not None and self._stop is stop

        def done(draft: FilmDraft) -> None:
            if not mine():
                draft.discard()
                return
            self._stop = None
            self._draft = draft
            self.review.show_draft(draft)
            self._pages.setCurrentIndex(2)

        def failed(exc: Exception) -> None:
            if not mine():
                return
            self._stop = None
            self._pages.setCurrentIndex(0)
            if not isinstance(exc, FilmCancelledError):
                logger.warning("add_film: could not make the scenes: %s", exc)
                self.choices.say(message_of(exc))

        stop = self._stop = self._service.make(
            request,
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
        """Drop the scenes made and choose again."""
        self._drop()
        self._pages.setCurrentIndex(0)

    def _drop(self) -> None:
        if self._draft is not None:
            self._draft.discard()
            self._draft = None

    def _add(self) -> None:
        """Add the scenes ticked, then close."""
        draft = self._draft
        if draft is None:
            return
        self.review.setEnabled(False)

        def added(count: int) -> None:
            self._drop()
            self.accept()
            anki_compat.show_tooltip(
                t(
                    "Scenes added to “{deck}”: {count}.",
                    "Số cảnh đã thêm vào “{deck}”: {count}.",
                    count=count,
                    deck=deck_of(draft.request.name),
                ),
                5000,
            )

        def failed(exc: Exception) -> None:
            logger.exception("add_film: could not add the scenes", exc_info=exc)
            self.review.setEnabled(True)
            self.review.say(
                t(
                    "The scenes could not be added: {error}",
                    "Không thêm được các cảnh: {error}",
                    error=exc,
                )
            )

        self._service.add(draft, self.review.chosen(), added, failed)

    def abandon(self) -> None:
        """Close at once, asking nothing: the profile is closing."""
        self._cancel()
        self._drop()
        self.done(0)

    # --- closing --------------------------------------------------------------------------------
    def reject(self) -> None:
        """Close: ask first when scenes made would be lost."""
        if self._draft is not None:
            from aqt.utils import askUser

            if not askUser(
                t(
                    "Close and throw these scenes away? None of them has been added.",
                    "Đóng và bỏ các cảnh này? Chưa có cảnh nào được thêm.",
                ),
                parent=self,
                defaultno=True,
            ):
                return
        self._cancel()
        self._drop()
        super().reject()
