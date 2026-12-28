"""The Add tapes window (:class:`AddTapesWindow`): choose a deck, wait, look, add.

Nothing is in the collection until **Add** on the last step. Closing the window, or going back,
stops the work and deletes the sounds read.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.recordings import WavFile
from omnia.core.language.i18n import Text, message_of, t
from omnia.core.system import anki_compat
from omnia.core.system.native_runtimes.audio_codec.film import FilmCancelledError
from omnia.gui.samples.sample.dictation_notebook.add_tapes.decks import (
    DeckContent,
    DeckForm,
)
from omnia.gui.samples.sample.dictation_notebook.add_tapes.doubts import DoubtSheet
from omnia.gui.samples.sample.dictation_notebook.add_tapes.look import notebook
from omnia.gui.shell.kit.maker import MakerWindow, WorkPlan, WorkStep
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (
    TapesDraft,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.job import (
    CHOOSING,
    CUTTING,
    HEARING,
)

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.service import (
        AddTapesService,
    )

logger = get_logger("add_tapes")

#: The sample whose page in the settings window has the models.
_SAMPLE = "dictation-notebook"
#: Said during a stage once it is known how many tapes there are.
_SENTENCES = {
    CUTTING: Text(
        "Finding the lines on tape {at} of {total}",
        "Đang tìm các câu trong băng {at}/{total}",
    ),
    HEARING: Text("Listening to tape {at} of {total}", "Đang nghe băng {at}/{total}"),
}


class AddTapesWindow(MakerWindow):
    """Asks for a deck, makes its tapes, shows the doubts, adds them.

    Args:
        service: The running feature.
        parent: The window it opens over.
    """

    def __init__(self, service: AddTapesService, parent: Any) -> None:
        super().__init__(
            parent,
            title=t("Add tapes", "Thêm băng"),
            look=notebook(),
            handlers={
                "install": lambda _data: self._install(),
                "deck": self._on_deck,
                "settings": lambda _data: self.open_settings(
                    _settings_pane(), self._look_again
                ),
                "make": lambda _data: self._make(),
                "stop": lambda _data: self._cancel(),
                "tick": self._on_tick,
                "tick_all": self._on_tick_all,
                "play": self._on_play,
                "back": lambda _data: self._back(),
                "add": lambda _data: self._add(),
            },
            size=(960, 640),
            minimum=(460, 440),
        )
        self._service = service
        self._sheet: Optional[DoubtSheet] = None
        self._codec = "" if service.is_ready() else "needed"
        self._message = ""
        names = {deck_id: name for deck_id, name in anki_compat.deck_names()}
        self._form = DeckForm(
            list(names.values()),
            names.get(anki_compat.selected_deck_id(), ""),
            installed=bool(service.note_type),
        )
        self._look()

    # --- what is on screen ------------------------------------------------------------------------
    def _show(self) -> None:
        """Have the page show where things stand."""
        if self._sheet is not None:
            self.show_state({"step": "review", "say": "", **self._sheet.payload()})
            return
        codec = {
            "needed": t(
                "Reading the sounds needs Omnia's audio codec (about 40 MB, once).",
                "Để đọc âm thanh, cần bộ mã hóa âm thanh của Omnia (khoảng 40 MB, cài một "
                "lần).",
            ),
            "installing": t("Installing…", "Đang cài…"),
        }
        self.show_state(
            {
                "step": "choose",
                "say": self._message,
                "codec": self._codec,
                "codec_said": codec.get(self._codec, ""),
                "who": DeckForm.who(self._service.models()),
                **self._form.payload(codec=not self._codec),
            }
        )

    def _install(self) -> None:
        self._codec, self._message = "installing", ""
        self._show()

        def done() -> None:
            self._codec = ""
            self._show()

        def failed(exc: Exception) -> None:
            self._codec, self._message = "needed", message_of(exc)
            self._show()

        self._service.install_codec(done, failed)

    # --- the deck ----------------------------------------------------------------------------
    def _on_deck(self, data: dict[str, Any]) -> None:
        if self._form.choose(str(data.get("name", ""))):
            self._look()

    def _look(self) -> None:
        """Say what the chosen deck holds, read off the Qt thread."""
        self._message = ""
        self._form.content = None
        self._show()
        deck = self._form.chosen
        if not self._form.installed or not deck:
            return

        def found(content: DeckContent) -> None:
            if self._form.chosen == deck and not self.work.busy:
                self._form.content = content
                self._show()

        def failed(exc: Exception) -> None:
            logger.warning("add_tapes: the deck could not be read: %s", exc)
            if self._form.chosen == deck:
                self._message = message_of(exc)
                self._show()

        service = self._service
        anki_compat.run_in_background(
            lambda: DeckContent(*service.found(deck), service.notes().deck(deck)),
            on_success=found,
            on_failure=failed,
        )

    def _look_again(self) -> None:
        """The learner has been to the settings: the models, or the deck, may be others now."""
        self._service = self._service.current()
        self._form.installed = bool(self._service.note_type)
        self._look()

    # --- the work -----------------------------------------------------------------------------
    def _make(self) -> None:
        """Make the tapes found in the chosen deck."""
        tapes = self._form.tapes
        if not tapes or self._codec or self.work.busy:
            return
        self._message = ""
        models = self._service.models()
        steps = [WorkStep(Text("Lines", "Lời thoại"), (CUTTING,), 1)]
        if models.compare and models.stt is not None:
            steps.append(
                WorkStep(
                    Text("Compared with the sound", "So với âm thanh"), (HEARING,), 5
                )
            )
        if models.llm is not None:
            steps.append(
                WorkStep(Text("Phrases to write", "Cụm từ cần viết"), (CHOOSING,), 3)
            )
        plan = WorkPlan(steps, _SENTENCES)

        def show(work: dict[str, Any], done: int = 0, total: int = 0) -> None:
            self.show_state(
                {
                    "step": "work",
                    "work": work,
                    "count": len(tapes),
                    "at": min(done + 1, total) if total else 0,
                    "label": tapes[min(done, len(tapes) - 1)].label,
                    "meanwhile": t(
                        "You can go on using Anki. Nothing is added until you have seen it.",
                        "Bạn vẫn dùng Anki được. Chưa có gì được thêm cho tới khi bạn xem.",
                    ),
                }
            )

        def progress(stage: Text, done: int, total: int) -> None:
            show(plan.at(stage, done, total), done, total)

        def done(draft: TapesDraft) -> None:
            self._sheet = DoubtSheet(draft)
            self._show()

        def failed(exc: Exception) -> None:
            if not isinstance(exc, FilmCancelledError):
                logger.warning("add_tapes: could not make the tapes: %s", exc)
                self._message = message_of(exc)
            self._show()

        show(plan.start(t("Starting…", "Đang bắt đầu…")))
        self.work.begin(
            lambda heard: self._service.make(
                tapes,
                on_progress=heard.meanwhile(progress),
                on_done=heard.last(done, too_late=lambda draft: draft.discard()),
                on_failed=heard.last(failed),
            )
        )

    def _cancel(self) -> None:
        """Stop the work under way, and choose again."""
        self.work.stop()
        self._show()

    # --- the tapes made -------------------------------------------------------------------------
    def _on_tick(self, data: dict[str, Any]) -> None:
        if self._sheet is not None:
            self._sheet.tick(int(data.get("number", -1)), bool(data.get("on")))
            self.tell("ticks", self._sheet.ticks())

    def _on_tick_all(self, data: dict[str, Any]) -> None:
        if self._sheet is not None:
            self._sheet.tick_all(bool(data.get("on")))
            self.tell("ticks", self._sheet.ticks())

    def _on_play(self, data: dict[str, Any]) -> None:
        """Play a line, as the card will."""
        sheet, number = self._sheet, int(data.get("number", -1))
        found = sheet.line(number) if sheet is not None else None
        if sheet is None or found is None:
            return
        tape, line = found
        sound = WavFile(sheet.draft.sound_of(tape)).between(line.start, line.end)
        anki_compat.play_audio(sound, "wav")
        self.tell("playing", {"number": number, "seconds": line.end - line.start})

    def _back(self) -> None:
        """Drop what was made and choose again."""
        self._drop()
        self._look()

    def _drop(self) -> None:
        sheet, self._sheet = self._sheet, None
        if sheet is not None:
            sheet.draft.discard()

    def _add(self) -> None:
        """Add the tapes, then close."""
        sheet, deck = self._sheet, self._form.chosen
        if sheet is None or not sheet.draft.ready:
            return
        self.tell("adding", {"on": True, "say": ""})

        def added(count: int) -> None:
            self._drop()
            self.accept()
            anki_compat.show_tooltip(
                t(
                    "Tapes added to “{deck}”: {count}.",
                    "Đã thêm {count} băng vào “{deck}”.",
                    count=count,
                    deck=self._service.notes().deck(deck),
                ),
                5000,
            )

        def failed(exc: Exception) -> None:
            logger.exception("add_tapes: could not add the tapes", exc_info=exc)
            said = t(
                "They could not be added: {error}",
                "Không thêm được: {error}",
                error=exc,
            )
            self.tell("adding", {"on": False, "say": said})

        self._service.add(deck, sheet.chosen(), added, failed)

    # --- closing --------------------------------------------------------------------------------
    def lost(self) -> str:
        """Tapes made and not added would be lost."""
        if self._sheet is None:
            return ""
        return t(
            "The tapes made are not added yet. Close and lose them?",
            "Băng đã tạo chưa được thêm. Đóng và bỏ chúng?",
        )

    def let_go(self) -> None:
        """Stop the work, drop the sounds read."""
        super().let_go()
        self._drop()


def _settings_pane() -> str:
    from omnia.gui.shell.settings.page.entries import SAMPLE_PANE_PREFIX

    return SAMPLE_PANE_PREFIX + _SAMPLE
