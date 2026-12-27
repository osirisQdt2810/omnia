"""The first page (:class:`ChoicePage`): which film, and how to make its scenes.

Only the film is needed: everything else starts on what the film brings, and on a speech model
when it brings no subtitle.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from aqt.qt import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from omnia.core.language.i18n import message_of, t, tr
from omnia.core.system import anki_compat
from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo
from omnia.gui.samples.sample.movie_listening.add_film.wording import Wording
from omnia.gui.shell.kit.widgets import hint_label
from omnia.plugins.samples.sample.movie_listening.add_film.config import (
    CLEAR,
    SMALL,
    SOUND,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines import clock
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    FILE,
    MODEL,
    NONE,
    FilmRequest,
    LineSource,
    slug_of,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.sources import (
    ENGLISH,
    OTHER,
    VIETNAMESE,
    SourceFinder,
)

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
        AddFilmService,
    )

#: MB a minute of film kept, at most, for each picture (ADR-151).
_WEIGHTS = {SMALL: 2.0, CLEAR: 3.0, SOUND: 0.3}
#: How much of a film is kept, at most: the rest has no dialogue.
_KEPT = 0.75
#: The files offered first; any other the codec reads can be picked too.
VIDEOS = (".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v", ".ts")
PODCASTS = (".mp3", ".m4a", ".m4b", ".wav", ".aac", ".ogg", ".opus", ".flac")
#: The combo entry that opens a file picker.
_PICK = "pick"


def seconds_of(text: str) -> Optional[float]:
    """``1:02:03``, ``12:30`` or ``45`` as seconds; None when it is empty or not a time."""
    parts = text.strip().split(":")
    if not text.strip() or len(parts) > 3:
        return None
    try:
        values = [float(part) for part in parts]
    except ValueError:
        return None
    if any(value < 0 for value in values):
        return None
    total = 0.0
    for value in values:
        total = total * 60 + value
    return total


class ChoicePage(QWidget):
    """The film and its choices.

    Args:
        service: The running feature.
        make: Called with the request when the learner asks for the scenes.
        parent: The window.
    """

    def __init__(
        self,
        service: AddFilmService,
        make: Callable[[FilmRequest], None],
        parent: Any,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._make = make
        self._film: Optional[FilmInfo] = None
        self._asked: Optional[Path] = None
        self._speech, self._no_speech = service.speech_model()
        self._text, self._no_text = service.text_model()
        self._build()
        self._refresh()

    # --- building -------------------------------------------------------------------------------
    def _build(self) -> None:
        layout = QVBoxLayout(self)
        self._codec = self._codec_row()
        layout.addWidget(self._codec)
        form = QFormLayout()
        self._path = QLabel(t("Nothing chosen", "Chưa chọn gì"), self)
        self._path.setWordWrap(True)
        pick = QPushButton(
            t("Choose a video or podcast…", "Chọn video hoặc podcast…"), self
        )
        pick.clicked.connect(lambda: self._pick_film())
        film = QHBoxLayout()
        film.addWidget(self._path, 1)
        film.addWidget(pick)
        self._kind = QLabel(tr(Wording.of(None).name), self)
        form.addRow(self._kind, film)
        self._name = QLineEdit(self)
        self._name.textChanged.connect(lambda _text: self._refresh())
        form.addRow(t("Name", "Tên"), self._name)
        self._sound = QComboBox(self)
        form.addRow(t("Sound track", "Track âm thanh"), self._sound)
        self._english = self._combo()
        form.addRow(t("English lines", "Lời thoại tiếng Anh"), self._english)
        self._vietnamese = self._combo()
        form.addRow(t("Vietnamese lines", "Lời thoại tiếng Việt"), self._vietnamese)
        self._compare = QCheckBox(
            t(
                "The speech model also compares them with the sound",
                "Model giọng nói cũng so chúng với âm thanh",
            ),
            self,
        )
        self._compare.setChecked(self._service.settings.compare)
        form.addRow("", self._compare)
        self._picture = QComboBox(self)
        for label, value in (
            (t("Small video", "Video nhỏ"), SMALL),
            (t("Clearer video", "Video rõ hơn"), CLEAR),
            (
                t(
                    "Sound only (smallest; plays on every phone)",
                    "Chỉ âm thanh (nhỏ nhất; phát được trên mọi điện thoại)",
                ),
                SOUND,
            ),
        ):
            self._picture.addItem(label, value)
        self._picture.setCurrentIndex(
            max(0, self._picture.findData(self._service.settings.picture))
        )
        self._picture.currentIndexChanged.connect(lambda _index: self._refresh())
        self._picture_label = QLabel(t("Picture", "Hình"), self)
        form.addRow(self._picture_label, self._picture)
        self._from, self._to = QLineEdit(self), QLineEdit(self)
        self._from.setPlaceholderText(t("the start", "từ đầu"))
        self._to.setPlaceholderText(t("the end", "đến hết"))
        part = QHBoxLayout()
        for box in (self._from, self._to):
            box.textChanged.connect(lambda _text: self._refresh())
            part.addWidget(box)
        part.insertWidget(1, QLabel("–", self))
        form.addRow(t("Part (like 12:30)", "Đoạn (như 12:30)"), part)
        layout.addLayout(form)
        self._about = hint_label(self, "")
        layout.addWidget(self._about)
        self._models = hint_label(self, self._models_text())
        layout.addWidget(self._models)
        layout.addStretch(1)
        self._message = QLabel(self)
        self._message.setWordWrap(True)
        self._message.setVisible(False)
        layout.addWidget(self._message)
        self._go = QPushButton(tr(Wording.of(None).make), self)
        self._go.setDefault(True)
        self._go.clicked.connect(lambda: self._start())
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self._go)
        layout.addLayout(row)

    def _codec_row(self) -> QWidget:
        """Said, with its button, while the codec a film needs is not installed."""
        row = QWidget(self)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        self._codec_text = QLabel(
            t(
                "Reading the file needs Omnia's audio codec (about 40 MB, once).",
                "Để đọc file, cần bộ mã hóa âm thanh của Omnia (khoảng 40 MB, cài một lần).",
            ),
            row,
        )
        self._codec_text.setWordWrap(True)
        self._codec_button = QPushButton(t("Install", "Cài"), row)
        self._codec_button.clicked.connect(lambda: self._install())
        layout.addWidget(self._codec_text, 1)
        layout.addWidget(self._codec_button)
        row.setVisible(not self._service.is_ready())
        return row

    def _combo(self) -> QComboBox:
        box = QComboBox(self)
        box.activated.connect(lambda _index, combo=box: self._picked(combo))
        box.currentIndexChanged.connect(lambda _index: self._refresh())
        return box

    def _models_text(self) -> str:
        """Which models are used, and where they are changed."""
        speech = self._speech.model or self._speech.name if self._speech else ""
        return t(
            "Speech model: {speech}. Change the models in Omnia → Samples → Movie "
            "Listening.",
            "Model giọng nói: {speech}. Đổi các model ở Omnia → Mẫu → Movie Listening.",
            speech=speech or self._no_speech,
        )

    # --- the film ---------------------------------------------------------------------------------
    def _install(self) -> None:
        self._codec_button.setEnabled(False)
        self._codec_text.setText(t("Installing…", "Đang cài…"))

        def done() -> None:
            self._codec.setVisible(False)
            self._refresh()
            if self._asked is not None and self._film is None:
                self.open_film(self._asked)

        def failed(exc: Exception) -> None:
            self._codec_button.setEnabled(True)
            self._codec_text.setText(message_of(exc))

        self._service.install_codec(done, failed)

    def _pick_film(self) -> None:
        path = anki_compat.pick_file(
            title=t("Choose a video or podcast", "Chọn một video hoặc podcast"),
            file_filter=t(
                "Videos and podcasts ({files});;All files (*)",
                "Video và podcast ({files});;Mọi tệp (*)",
                files=" ".join("*" + suffix for suffix in (*VIDEOS, *PODCASTS)),
            ),
            parent=self,
        )
        if path:
            self.open_film(Path(path))

    def open_film(self, path: Path) -> None:
        """Read what ``path`` holds and offer it."""
        self._asked, self._film = path, None
        self._path.setText(path.name)
        self._name.setText(SourceFinder.title(path))
        self.say("")
        self._refresh()
        if not self._service.is_ready():
            return

        def failed(exc: Exception) -> None:
            if self._asked == path:
                self.say(message_of(exc))

        self._service.probe(path, lambda film: self._found(film), failed)

    def _found(self, film: FilmInfo) -> None:
        if film.path != self._asked:
            return  # another film was chosen since
        self._film = film
        self._sound.clear()
        for number, track in enumerate(film.sounds, 1):
            name = " ".join(part for part in (track.language, track.title) if part)
            self._sound.addItem(f"{number}. {name}".strip(" ."), track.index)
        # An English track when the film has several.
        english = [n for n, s in enumerate(film.sounds) if s.language in ("eng", "en")]
        self._sound.setCurrentIndex(english[0] if english else 0)
        if not film.sounds:
            self.say(t("This file has no sound.", "File này không có âm thanh."))
        words = Wording.of(film)
        self._kind.setText(tr(words.name))
        self._go.setText(tr(words.make))
        # A podcast has no picture to choose.
        for part in (self._picture_label, self._picture):
            part.setVisible(film.video >= 0)
        self._fill_sources(film)
        self._refresh()

    def _fill_sources(self, film: FilmInfo) -> None:
        found = SourceFinder().find(film)
        self._english.clear()
        self._vietnamese.clear()
        for language in (ENGLISH, OTHER):
            for subtitle in found:
                if subtitle.language == language:
                    self._english.addItem(
                        t("Subtitle: {name}", "Phụ đề: {name}", name=subtitle.name),
                        subtitle.source,
                    )
        listens = self._english.count()
        self._english.addItem(
            t("A speech model listens", "Model giọng nói nghe và viết"),
            LineSource(MODEL),
        )
        self._english.addItem(self._pick_label(), _PICK)
        # A subtitle in a language nobody could tell is offered, never chosen for the learner.
        sure = bool(found) and any(s.language == ENGLISH for s in found)
        self._english.setCurrentIndex(0 if sure else listens)
        for subtitle in found:
            if subtitle.language == VIETNAMESE:
                self._vietnamese.addItem(
                    t("Subtitle: {name}", "Phụ đề: {name}", name=subtitle.name),
                    subtitle.source,
                )
        self._vietnamese.addItem(
            t("A text model translates", "Model văn bản dịch"), LineSource(MODEL)
        )
        self._vietnamese.addItem(t("None", "Không"), LineSource(NONE))
        self._vietnamese.addItem(self._pick_label(), _PICK)
        if self._text is None and self._vietnamese.count() == 3:
            self._vietnamese.setCurrentIndex(1)

    @staticmethod
    def _pick_label() -> str:
        return t("Choose a subtitle file…", "Chọn file phụ đề…")

    def _picked(self, combo: QComboBox) -> None:
        """ "Choose a subtitle file…" was picked: ask for it, and put it in the list."""
        if combo.currentData() != _PICK:
            return
        path = anki_compat.pick_file(
            title=t("Choose a subtitle file", "Chọn file phụ đề"),
            file_filter=t("Subtitles (*.srt *.vtt)", "Phụ đề (*.srt *.vtt)"),
            parent=self,
            start_dir=str(self._asked.parent) if self._asked else "",
        )
        if path:
            name = t("Subtitle: {name}", "Phụ đề: {name}", name=Path(path).name)
            combo.insertItem(0, name, LineSource(FILE, path=Path(path)))
        combo.setCurrentIndex(0)

    # --- what is asked for ------------------------------------------------------------------------
    def request(self) -> Optional[FilmRequest]:
        """What is chosen now, or None while something is missing."""
        film, english = self._film, self._english.currentData()
        vietnamese = self._vietnamese.currentData()
        name = " ".join(self._name.text().split())
        if (
            film is None
            or not film.sounds
            or not name
            or not isinstance(english, LineSource)
            or not isinstance(vietnamese, LineSource)
        ):
            return None
        settings = self._service.settings
        return FilmRequest(
            film=film,
            name=name,
            sound=int(self._sound.currentData()),
            english=english,
            vietnamese=vietnamese,
            picture=settings.picture_of(str(self._picture.currentData())),
            start=seconds_of(self._from.text()) or 0.0,
            end=seconds_of(self._to.text()),
            compare=self._compare.isChecked(),
            named=settings.name_scenes,
        )

    def problem(self) -> str:
        """Why the scenes cannot be made as things are chosen, or ``""``."""
        for box in (self._from, self._to):
            if box.text().strip() and seconds_of(box.text()) is None:
                return t(
                    "Write a time like 12:30 or 1:05:00.",
                    "Viết thời gian như 12:30 hoặc 1:05:00.",
                )
        request = self.request()
        if request is None:
            return ""
        if request.until <= request.start:
            return t(
                "The part ends before it starts.",
                "Đoạn này kết thúc trước khi bắt đầu.",
            )
        if request.english.kind == MODEL and self._speech is None:
            return t(
                "Writing the lines needs a speech model: {reason}",
                "Để viết lời thoại, cần một model giọng nói: {reason}",
                reason=self._no_speech,
            )
        if request.vietnamese.kind == MODEL and self._text is None:
            return t(
                "Translating needs a text model: {reason}",
                "Để dịch, cần một model văn bản: {reason}",
                reason=self._no_text,
            )
        return ""

    def _refresh(self) -> None:
        """Say what will be made, and whether it can be."""
        if not hasattr(self, "_go"):
            return  # still being built
        problem, request = self.problem(), self.request()
        english = self._english.currentData()
        by_subtitle = isinstance(english, LineSource) and english.kind != MODEL
        self._compare.setVisible(by_subtitle)
        self._compare.setEnabled(self._speech is not None)
        self._go.setEnabled(
            request is not None and not problem and self._service.is_ready()
        )
        self._about.setText(problem or (self._about_text(request) if request else ""))

    def _about_text(self, request: FilmRequest) -> str:
        minutes = (request.until - request.start) / 60
        picture = SOUND if request.talk else str(self._picture.currentData())
        # A podcast is talk from end to end.
        weight = minutes * (1.0 if request.talk else _KEPT) * _WEIGHTS[picture]
        words = Wording.of(request.film)
        text = tr(words.length).format(
            length=clock(minutes * 60, tenths=False),
            size=max(1, round(weight)),
            deck=self._service.deck(request.name),
        )
        known = self._service.known(slug_of(request.name))
        if not known:
            return text
        return text + "\n" + tr(words.known).format(count=known)

    def _start(self) -> None:
        request = self.request()
        if request is None or self.problem():
            return
        if not self._service.note_type:
            self.say(
                t(
                    "Install the Movie Listening sample first.",
                    "Hãy cài mẫu Movie Listening trước.",
                )
            )
            return
        self.say("")
        self._make(request)

    def say(self, message: str) -> None:
        """Show ``message`` above the button (``""``: nothing)."""
        self._message.setText(message)
        self._message.setVisible(bool(message))
