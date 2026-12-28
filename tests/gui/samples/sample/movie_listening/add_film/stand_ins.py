"""Stand-ins for the tests of the Add a film window: a film, its service, a draft."""

from __future__ import annotations

import threading
from pathlib import Path
from types import SimpleNamespace

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.core.system.native_runtimes.audio_codec.film import (  # isort: skip
    FilmInfo,
    FilmTrack,
)
from omnia.plugins.samples.sample.movie_listening.add_film.checking import (  # isort: skip
    SceneReport,
)
from omnia.plugins.samples.sample.movie_listening.add_film.checking.report import (  # isort: skip
    Finding,
)
from omnia.plugins.samples.sample.movie_listening.add_film.config import (  # isort: skip
    AddFilmSettings,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (  # isort: skip
    DraftScene,
    FilmDraft,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (  # isort: skip
    MODEL,
    FilmRequest,
    LineSource,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.waiting import (  # isort: skip
    WaitingFilms,
)
from omnia.plugins.samples.sample.movie_listening.add_film.scenes import (  # isort: skip
    Scene,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import (  # isort: skip
    FilmLine,
)

SOUND = FilmTrack(1, "audio", language="eng")


def film(path: Path = Path("A Film.mkv"), *tracks: FilmTrack, **more) -> FilmInfo:
    values = {"duration": 1200.0, "video": 0, **more}
    return FilmInfo(path, tracks=tracks or (SOUND,), **values)


def episode(path: Path = Path("Talk.mp3")) -> FilmInfo:
    return film(path, video=-1)


class Service:
    """The running feature: every model there, nothing in the collection; what the window starts
    is kept in ``started`` for the test to answer."""

    def __init__(self, **settings) -> None:
        self.settings = AddFilmSettings(**settings)
        self.speech = SimpleNamespace(model="ears-1", name="ears")
        self.text = SimpleNamespace(model="words-1")
        self.scenes_known, self.asked_deck = 0, []
        self.ready, self.note_type, self.asks = True, "Movie Listening", False
        self.started: dict[str, SimpleNamespace] = {}
        self.waiting, self.shelves = WaitingFilms(), 0

    def speech_model(self):
        return self.speech, "" if self.speech else "choose a speech model"

    def text_model(self):
        return self.text, "" if self.text else "choose a text model"

    def deck(self, name):
        self.asked_deck.append(name)
        return f"Movie Listening::{name}"

    def known(self, _slug):
        return self.scenes_known

    def put_aside(self, draft):
        self.waiting.put(draft)

    def open_shelf(self):
        self.shelves += 1

    def is_ready(self):
        return self.ready

    def current(self):
        return self

    def _start(self, what, **given):
        given["stop"] = threading.Event()
        self.started[what] = SimpleNamespace(**given)
        return given["stop"]

    def install_codec(self, on_done, on_failed):
        self._start("install", done=on_done, failed=on_failed)

    def probe(self, path, on_done, on_failed):
        self._start("probe", path=path, done=on_done, failed=on_failed)

    def lines(self, path, source, on_done):
        return self._start("lines", path=path, source=source, done=on_done)

    def stills(self, film, count, *, on_still, on_large):
        return self._start("stills", count=count, still=on_still, large=on_large)

    def waves(self, paths, bars, on_done):
        return self._start("waves", paths=paths, bars=bars, done=on_done)

    def make(self, request, *, on_progress, on_done, on_failed, on_still):
        return self._start(
            "make",
            request=request,
            step=on_progress,
            still=on_still,
            done=on_done,
            failed=on_failed,
        )

    def add(self, draft, scenes, on_done, on_failed):
        self._start("add", scenes=scenes, done=on_done, failed=on_failed)


def made(number: int, folder: Path, *found: Finding, **more) -> DraftScene:
    """Scene ``number``, a minute long, with two lines; its clip weighs half a megabyte."""
    start = number * 100.0
    clip = folder / f"mv-a-film-{int(start):05d}.webm"
    clip.write_bytes(b"\0" * 500_000)
    lines = (
        FilmLine(start + 1, start + 3, "Where are we going now?", "Ta đi đâu đây?"),
        FilmLine(start + 4, start + 6, "Down to the old harbour."),
    )
    scene = Scene(start, start + 60, lines, **more)
    return DraftScene(number, scene, clip, SceneReport(tuple(found)))


def draft(folder: Path, *scenes: DraftScene, of: FilmInfo | None = None) -> FilmDraft:
    folder.mkdir(exist_ok=True)
    request = FilmRequest(
        of or film(), "A Film", 1, LineSource(MODEL), LineSource(MODEL)
    )
    return FilmDraft(request, folder, scenes=list(scenes))
