"""The Add a film window (:class:`AddFilmWindow`): open, choose, wait, look, add.

Nothing is in the collection until **Add** on the last step. Closing the window, or going back,
stops the work and deletes the clips made.
"""

from __future__ import annotations

import threading
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, message_of, t, tr
from omnia.core.system import anki_compat
from omnia.core.system.native_runtimes.audio_codec.film import (
    FilmCancelledError,
    FilmInfo,
)
from omnia.gui.samples.sample.movie_listening.add_film.form import FilmForm
from omnia.gui.samples.sample.movie_listening.add_film.sheet import SceneSheet
from omnia.gui.samples.sample.movie_listening.add_film.stills import JPEG, FilmPictures
from omnia.gui.samples.sample.movie_listening.add_film.wording import Wording
from omnia.gui.samples.sample.movie_listening.cinema import cinema
from omnia.gui.shell.kit.assets import read_asset, read_assets
from omnia.gui.shell.kit.maker import MakerLook, MakerWindow, as_data_url
from omnia.plugins.samples.sample.movie_listening.add_film.lines import SubtitleText
from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import FilmDraft
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    FilmRequest,
    LineSource,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.sources import (
    SourceFinder,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import FilmLine

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
        AddFilmService,
    )

logger = get_logger("add_film")

#: The files offered first; any other the codec reads can be picked too.
VIDEOS = (".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v", ".ts")
PODCASTS = (".mp3", ".m4a", ".m4b", ".wav", ".aac", ".ogg", ".opus", ".flac")
#: Those the screen names: the usual ones.
SHOWN = "mp4, mkv, mov · mp3, m4a, wav"
#: The sample whose page in the settings window has the models.
_SAMPLE = "movie-listening"
#: The page's script, in the order it is put together: the steps, what they are made of first.
_SCRIPTS = [
    "pictures.js",
    "opening.js",
    "strip.js",
    "choosing.js",
    "sheet.js",
    "scene.js",
    "page.js",
]


def add_film_look() -> MakerLook:
    """The window's look: the cinema, and the steps of a film in it."""
    return cinema(
        read_asset(__file__, "web", "film.css"),
        read_assets(__file__, "web", names=_SCRIPTS),
    )


def _settings_pane() -> str:
    from omnia.gui.shell.settings.page.entries import SAMPLE_PANE_PREFIX

    return SAMPLE_PANE_PREFIX + _SAMPLE


class AddFilmWindow(MakerWindow):
    """Asks for a film, makes its scenes, shows them, adds the ones kept.

    Args:
        service: The running feature.
        parent: The window it opens over.
    """

    def __init__(self, service: AddFilmService, parent: Any) -> None:
        super().__init__(
            parent,
            title=t("Add a film", "Thêm phim"),
            look=add_film_look(),
            handlers={
                "pick_film": lambda _data: self.later(self._pick_film),
                "install": lambda _data: self._install(),
                "name": self._on_name,
                "choose": self._on_choose,
                "compare": self._on_compare,
                "part": self._on_part,
                "pick_lines": self._on_pick_lines,
                "settings": lambda _data: self.open_settings(
                    _settings_pane(), self._look_again
                ),
                "another": lambda _data: self._start_over(),
                "make": lambda _data: self._start(),
                "stop": lambda _data: self._cancel(),
                "tick": self._on_tick,
                "clip": self._on_clip,
                "play_outside": self._on_play_outside,
                "back": lambda _data: self._back(),
                "add": lambda _data: self._add(),
                "shelf": lambda _data: self.later(self._service.open_shelf),
            },
            size=(880, 660),
            minimum=(460, 440),
        )
        self._service = service
        self._pictures = FilmPictures(service, self.tell)
        self._asked: Optional[Path] = None
        self._reading: Optional[threading.Event] = None
        self._form: Optional[FilmForm] = None
        self._sheet: Optional[SceneSheet] = None
        self._codec = "" if service.is_ready() else "needed"
        self._message = ""
        self.take_files(self._take)
        self._show()

    # --- what is on screen ------------------------------------------------------------------------
    def _show(self) -> None:
        """Have the page show where things stand."""
        if self._sheet is not None:
            self.show_state({"step": "review", "say": "", **self._sheet.payload()})
        elif self._form is not None:
            form = self._form.payload()
            self.show_state({"step": "choose", "say": self._message, **form})
        else:
            self.show_state(self._opening())

    def _opening(self) -> dict[str, Any]:
        """The first step: the screen a film is dropped on."""
        asked = self._asked.name if self._asked is not None else ""
        reading = bool(asked) and not self._codec and not self._message
        codec = {
            "needed": t(
                "Reading the file needs Omnia's audio codec (about 40 MB, once).",
                "Để đọc file, cần bộ mã hóa âm thanh của Omnia (khoảng 40 MB, cài một lần).",
            ),
            "installing": t("Installing…", "Đang cài…"),
        }
        return {
            "step": "open",
            "asked": asked,
            "reading": reading,
            "codec": self._codec,
            "codec_said": codec.get(self._codec, ""),
            "say": self._message,
            "kinds": SHOWN,
        }

    # --- the film ---------------------------------------------------------------------------------
    def _install(self) -> None:
        self._codec, self._message = "installing", ""
        self._show()

        def done() -> None:
            self._codec = ""
            self._show()
            if self._asked is not None:
                self.open_film(self._asked)

        def failed(exc: Exception) -> None:
            self._codec, self._message = "needed", message_of(exc)
            self._show()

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

    def _take(self, path: Path) -> None:
        """A file was dropped: a film to begin with, or a subtitle for the one chosen."""
        if self.work.busy or self._sheet is not None:
            return
        if self._form is not None and path.suffix.lower() in SubtitleText.SUFFIXES:
            self._form.take_subtitle(path)
            self._changed()
            return
        self.open_film(path)

    def open_film(self, path: Path) -> None:
        """Read what ``path`` holds and offer it."""
        self._start_over(asked=path)
        if self._codec:
            return

        def failed(exc: Exception) -> None:
            if self._asked == path:
                self._message = message_of(exc)
                self._show()

        self._service.probe(path, lambda film: self._found(film), failed)

    def _found(self, film: FilmInfo) -> None:
        if film.path != self._asked or self._gone:
            return  # another film was chosen since
        self._form = FilmForm(self._service, film, SourceFinder.title(film.path))
        self._changed()
        self._pictures.of_film(film)

    def _start_over(self, asked: Optional[Path] = None) -> None:
        """Back to the first step, with ``asked`` being read."""
        self._pictures.stop()
        self._stop_reading()
        self._asked, self._form, self._message = asked, None, ""
        self._show()

    # --- the choices --------------------------------------------------------------------------
    def _changed(self) -> None:
        """Something was chosen: say what it comes to now."""
        self._message = ""
        self._read_lines()
        self._show()

    def _read_lines(self) -> None:
        """Read the chosen subtitle, to say how many lines and scenes there are in it."""
        form = self._form
        source = form.unread if form is not None else None
        self._stop_reading()
        if form is None or source is None:
            return
        chosen: LineSource = source

        def read(lines: Sequence[FilmLine]) -> None:
            form.heard(chosen, lines)
            if self._form is form and not self.work.busy and self._sheet is None:
                self._show()

        self._reading = self._service.lines(form.film.path, source, read)

    def _stop_reading(self) -> None:
        if self._reading is not None:
            self._reading.set()
            self._reading = None

    def _on_name(self, data: dict[str, Any]) -> None:
        if self._form is not None:
            self._form.name = str(data.get("name", ""))
            self._changed()

    def _on_choose(self, data: dict[str, Any]) -> None:
        if self._form is not None:
            self._form.choose(str(data.get("row")), str(data.get("key")))
            self._changed()

    def _on_compare(self, data: dict[str, Any]) -> None:
        if self._form is not None:
            self._form.compare = bool(data.get("on"))
            self._changed()

    def _on_part(self, data: dict[str, Any]) -> None:
        """A handle was moved (``end``, ``at``), a time typed (``end``, ``typed``), or the first
        five minutes or the whole film asked for (``what``)."""
        if self._form is None:
            return
        part, end = self._form.part, str(data.get("end", ""))
        at = data.get("at")
        if data.get("what") == "try":
            part.try_first()
        elif data.get("what") == "all":
            part.all()
        elif end in ("from", "to") and isinstance(at, (int, float)):
            part.put(end, float(at))
        elif end in ("from", "to"):
            part.type(end, str(data.get("typed", "")))
        self._changed()

    def _on_pick_lines(self, data: dict[str, Any]) -> None:
        row = str(data.get("row"))
        self.later(lambda: self._pick_lines(row))

    def _pick_lines(self, row: str) -> None:
        """Ask for a subtitle file for ``row``; none picked changes nothing."""
        form = self._form
        if form is None:
            return
        path = anki_compat.pick_file(
            title=t("Choose a subtitle file", "Chọn file phụ đề"),
            file_filter=t("Subtitles (*.srt *.vtt)", "Phụ đề (*.srt *.vtt)"),
            parent=self,
            start_dir=str(form.film.path.parent),
        )
        if path:
            form.pick(row, Path(path))
            self._changed()

    def _look_again(self) -> None:
        """The learner has been to the settings: the models may be others now."""
        self._service = self._service.current()
        if self._form is not None:
            self._form.look_again(self._service)
            self._changed()

    # --- the work -----------------------------------------------------------------------------
    def _start(self) -> None:
        form = self._form
        request = form.request() if form is not None else None
        if form is None or request is None or form.problem() is not None:
            return
        if not self._service.note_type:
            self._message = t(
                "Install the Movie Listening sample first.",
                "Hãy cài mẫu Movie Listening trước.",
            )
            self._show()
            return
        self._message = ""
        self._stop_reading()
        self._make(request)

    def _make(self, request: FilmRequest) -> None:
        """Make the scenes of ``request``."""
        form = self._form
        writes = form is not None and form.models[1]
        plan = Wording.of(request.film).plan(
            request, writes=writes, asks=self._service.asks
        )

        def show(work: dict[str, Any]) -> None:
            self.show_state(
                {
                    "step": "work",
                    "talk": request.talk,
                    "work": work,
                    "meanwhile": t(
                        "You can go on using Anki. Nothing is added until you have seen it.",
                        "Bạn vẫn dùng Anki được. Chưa có gì được thêm cho tới khi bạn xem.",
                    ),
                }
            )

        def progress(stage: Text, done: int, total: int) -> None:
            show(plan.at(stage, done, total))

        def failed(exc: Exception) -> None:
            if not isinstance(exc, FilmCancelledError):
                logger.warning("add_film: could not make the scenes: %s", exc)
                self._message = message_of(exc)
            self._show()

        show(plan.start(t("Starting…", "Đang bắt đầu…")))
        self.work.begin(
            lambda heard: self._service.make(
                request,
                on_progress=heard.meanwhile(progress),
                on_still=heard.meanwhile(
                    lambda jpeg: self.tell("hand", as_data_url(jpeg, JPEG))
                ),
                on_done=heard.last(
                    self._review, too_late=lambda draft: draft.discard()
                ),
                on_failed=heard.last(failed),
            )
        )

    def _cancel(self) -> None:
        """Stop the work under way, and choose again."""
        self.work.stop()
        self._show()

    # --- the scenes made ----------------------------------------------------------------------
    def _review(self, draft: FilmDraft) -> None:
        """Show the scenes of ``draft``, to look over and add."""
        self._sheet = SceneSheet(draft)
        self._show()
        self._pictures.of_scenes([(s.number, s.clip, s.still) for s in draft.scenes])

    def go_on(self, name: str) -> None:
        """Show the scenes of the film ``name``, made before and not added yet; nothing changes
        while this window has work or scenes of its own."""
        if self.work.busy or self._sheet is not None:
            return
        draft = self._service.waiting.take(name)
        if draft is not None:
            self._start_over()
            self._review(draft)

    def _on_tick(self, data: dict[str, Any]) -> None:
        if self._sheet is not None:
            self._sheet.tick(int(data.get("number", 0)), bool(data.get("on")))
            self.tell("ticks", self._sheet.ticks())

    def _on_clip(self, data: dict[str, Any]) -> None:
        """Hand the page the clip of a scene, read off the Qt thread."""
        made = self._sheet.scene(int(data.get("number", 0))) if self._sheet else None
        if made is None:
            return
        mime = "audio/mpeg" if made.clip.suffix == ".mp3" else "video/webm"

        def failed(exc: Exception) -> None:
            logger.warning("add_film: a clip could not be read: %s", exc)
            self.tell("clip", {"number": made.number, "src": ""})

        anki_compat.run_in_background(
            lambda: as_data_url(made.clip.read_bytes(), mime),
            on_success=lambda src: self.tell(
                "clip", {"number": made.number, "src": src}
            ),
            on_failure=failed,
            uses_collection=False,
        )

    def _on_play_outside(self, data: dict[str, Any]) -> None:
        """Open a scene's clip in the computer's own player: this page cannot play it."""
        made = self._sheet.scene(int(data.get("number", 0))) if self._sheet else None
        if made is not None:
            anki_compat.open_local_path(made.clip)

    def _back(self) -> None:
        """Drop the scenes made and choose again."""
        self._drop()
        self._show()

    def _drop(self) -> None:
        sheet, self._sheet = self._sheet, None
        if sheet is not None:
            sheet.draft.discard()

    def _add(self) -> None:
        """Add the scenes ticked, then close."""
        sheet = self._sheet
        if sheet is None or not sheet.chosen():
            return
        draft = sheet.draft
        self.tell("adding", {"on": True, "say": ""})

        def added(count: int) -> None:
            self._drop()
            deck = self._service.deck(draft.request.name)
            said = tr(Wording.of(draft.request.film).added)
            self.finish(said.format(count=count, deck=deck), deck)

        def failed(exc: Exception) -> None:
            logger.exception("add_film: could not add the scenes", exc_info=exc)
            said = t(
                "They could not be added: {error}",
                "Không thêm được: {error}",
                error=exc,
            )
            self.tell("adding", {"on": False, "say": said})

        self._service.add(draft, sheet.chosen(), added, failed)

    # --- closing --------------------------------------------------------------------------------
    def let_go(self) -> None:
        """Stop the work and what is being read or drawn. Scenes made and not added wait on the
        shelf: making them took minutes."""
        super().let_go()
        self._stop_reading()
        self._pictures.stop()
        self._asked = None
        sheet, self._sheet = self._sheet, None
        if sheet is not None:
            self._service.put_aside(sheet.draft)
            anki_compat.show_tooltip(
                tr(Wording.of(sheet.draft.request.film).waits), 6000
            )
