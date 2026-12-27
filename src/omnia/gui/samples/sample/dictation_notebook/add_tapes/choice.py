"""The first page (:class:`DeckPage`): the deck whose notes become tapes, and what is in it."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any

from aqt.qt import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from omnia.core.language.i18n import message_of, t
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.widgets import hint_label
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading import OldTape

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.service import (
        AddTapesService,
    )


class DeckPage(QWidget):
    """Asks for a deck.

    Args:
        service: The running feature.
        make: Called with the deck and its tapes when the learner asks for them.
        parent: The window.
    """

    def __init__(
        self,
        service: AddTapesService,
        make: Callable[[str, Sequence[OldTape]], None],
        parent: Any,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._make = make
        self._tapes: Sequence[OldTape] = ()
        layout = QVBoxLayout(self)
        lead = QLabel(
            t(
                "Notes with a sound and its lettered lines (A, B, C…) become tapes to write "
                "down. The notes you have stay as they are.",
                "Các note có âm thanh và các câu đánh chữ cái (A, B, C…) trở thành băng để "
                "chép chính tả. Các note bạn có vẫn giữ nguyên.",
            ),
            self,
        )
        lead.setWordWrap(True)
        layout.addWidget(lead)
        self._codec = self._codec_row()
        layout.addWidget(self._codec)
        self._deck = QComboBox(self)
        self._deck.setMaxVisibleItems(20)
        for deck_id, name in anki_compat.deck_names():
            self._deck.addItem(name, deck_id)
        current = self._deck.findData(anki_compat.selected_deck_id())
        self._deck.setCurrentIndex(max(0, current))
        self._deck.currentIndexChanged.connect(lambda _index: self.look())
        form = QFormLayout()
        form.addRow(t("Deck", "Deck"), self._deck)
        layout.addLayout(form)
        self._found = QLabel(self)
        self._found.setWordWrap(True)
        layout.addWidget(self._found)
        layout.addWidget(hint_label(self, self._who()))
        layout.addStretch(1)
        self._message = QLabel(self)
        self._message.setWordWrap(True)
        self._message.setVisible(False)
        layout.addWidget(self._message)
        self._go = QPushButton(t("Make the tapes", "Tạo băng"), self)
        self._go.setDefault(True)
        self._go.clicked.connect(lambda: self._start())
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self._go)
        layout.addLayout(row)
        self.look()

    def _codec_row(self) -> QWidget:
        """Said, with its button, while the codec a sound is read with is not installed."""
        row = QWidget(self)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        self._codec_text = QLabel(
            t(
                "Reading the sounds needs Omnia's audio codec (about 40 MB, once).",
                "Để đọc âm thanh, cần bộ mã hóa âm thanh của Omnia (khoảng 40 MB, cài một "
                "lần).",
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

    def _install(self) -> None:
        self._codec_button.setEnabled(False)
        self._codec_text.setText(t("Installing…", "Đang cài…"))

        def done() -> None:
            self._codec.setVisible(False)
            self._refresh()

        def failed(exc: Exception) -> None:
            self._codec_button.setEnabled(True)
            self._codec_text.setText(message_of(exc))

        self._service.install_codec(done, failed)

    def _who(self) -> str:
        """Which models hear and choose, and where they are changed."""
        models = self._service.models()
        none = t("none", "không có")
        hears = (models.stt.model or models.stt.name) if models.stt else none
        if not models.compare:
            hears = t("switched off", "đã tắt")
        chooses = str(getattr(models.llm, "model", "") or "") if models.llm else none
        return t(
            "Hears the sounds: {hears}. Chooses the key phrases: {chooses}. Change them in "
            "Omnia → Samples → Dictation Notebook.",
            "Nghe âm thanh: {hears}. Chọn cụm từ chính: {chooses}. Đổi ở Omnia → Mẫu → "
            "Dictation Notebook.",
            hears=hears,
            chooses=chooses or t("your text model", "model văn bản của bạn"),
        )

    # --- the deck ----------------------------------------------------------------------------
    def look(self) -> None:
        """Say what the chosen deck holds."""
        deck = self._deck.currentText()
        if not self._service.note_type:
            self._tapes = ()
            self._found.setText(
                t(
                    "Install the sample Dictation Notebook first.",
                    "Hãy cài mẫu Dictation Notebook trước.",
                )
            )
        else:
            self._tapes, made = self._service.found(deck)
            self._found.setText(
                self.told(len(self._tapes), made, self._service.notes().deck(deck))
            )
        self._refresh()

    @staticmethod
    def told(new: int, made: int, target: str) -> str:
        """What was found in a deck, in the learner's language."""
        if not new and not made:
            return t(
                "No such notes in this deck.", "Deck này không có note nào như vậy."
            )
        text = t(
            "Tapes to make: {new}. Already made: {made}.",
            "Băng sẽ tạo: {new}. Đã tạo: {made}.",
            new=new,
            made=made,
        )
        if not new:
            return text
        goes = t("They go to {deck}.", "Chúng nằm ở {deck}.", deck=target)
        return f"{text}\n{goes}"

    def _refresh(self) -> None:
        self._go.setEnabled(bool(self._tapes) and self._service.is_ready())

    def _start(self) -> None:
        self.say("")
        self._make(self._deck.currentText(), self._tapes)

    def say(self, message: str) -> None:
        """Show ``message`` over the button; ``""`` hides it."""
        self._message.setText(message)
        self._message.setVisible(bool(message))
