"""The windows that make notes, with what they make at hand (:class:`CannedFilms`,
:class:`CannedTapes`).

Add a film reads a film for minutes, with an audio codec and two models; Add tapes does the same to
sounds. A picture needs neither: the window is the real one, and the feature behind it answers from
``fixtures/media/making``: what a film holds, its stills, its scenes and what the check found.

The film is *Tears of Steel*, (CC) Blender Foundation | mango.blender.org (CC BY 3.0), the episode
VOA Learning English's (public domain): ``fixtures/media/making/README.md``.
"""

from __future__ import annotations

import json
import tempfile
import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo, FilmTrack
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (
    DraftLine,
    TapeDraft,
    TapesDraft,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.job import Models
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.service import (
    AddTapesService,
)
from omnia.plugins.samples.sample.movie_listening.add_film.checking.comparison import (
    LINE_NOT_HEARD,
)
from omnia.plugins.samples.sample.movie_listening.add_film.checking.report import (
    Finding,
    SceneReport,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (
    DraftScene,
    FilmDraft,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
    AddFilmService,
)
from omnia.plugins.samples.sample.movie_listening.add_film.scenes import Scene
from omnia.plugins.samples.sample.movie_listening.scene.fields import FilmLine

MAKING = Path(__file__).resolve().parents[1] / "fixtures" / "media" / "making"
#: What the two models are called in the pictures.
_EARS = SimpleNamespace(model="parakeet-tdt-0.6b", name="ears")
_WORDS = SimpleNamespace(model="gemma-3-12b", name="words")


class CannedFilms(AddFilmService):
    """Add a Film whose films are the fixtures' ``film.json`` and ``episode.json``.

    Args:
        real: The running feature: its settings and its note type are the picture's.
    """

    def __init__(self, real: AddFilmService) -> None:
        self.__dict__.update(real.__dict__)
        self._film: dict[str, Any] = {}

    def file(self, name: str) -> Path:
        """Have the window find film ``name`` (``film`` or ``episode``) at the path returned."""
        self._film = json.loads((MAKING / f"{name}.json").read_text(encoding="utf-8"))
        return Path("films") / str(self._film["file"])

    def is_ready(self) -> bool:
        return True

    @property
    def asks(self) -> bool:
        return True

    def speech_model(self) -> tuple[Any, str]:
        return _EARS, ""

    def text_model(self) -> tuple[Any, str]:
        return _WORDS, ""

    def probe(self, film: Path, on_done: Any, on_failed: Any) -> None:
        tracks = tuple(FilmTrack(**track) for track in self._film["tracks"])
        length, video = self._film["duration"], self._film["video"]
        on_done(FilmInfo(film, length, video, tracks=tracks))

    def stills(
        self, film: Any, count: int, *, on_still: Any, on_large: Any
    ) -> threading.Event:
        for number in range(count):
            on_still(number, (MAKING / f"strip-{number}.jpg").read_bytes())
        on_large((MAKING / "large.jpg").read_bytes())
        return threading.Event()

    def waves(
        self, sounds: Sequence[Path], bars: int, on_done: Callable[[Any], None]
    ) -> threading.Event:
        """Each file's wave is a stretch of the episode's own."""
        whole = self._film["wave"]
        on_done(
            [
                tuple(whole[(number * 11 + bar) % len(whole)] for bar in range(bars))
                for number in range(len(sounds))
            ]
        )
        return threading.Event()

    def lines(self, film: Path, source: Any, on_done: Any) -> threading.Event:
        on_done([line for scene in self._scenes() for line in scene.lines])
        return threading.Event()

    def make(self, request: Any, **told: Any) -> threading.Event:
        """The film's scenes, at once."""
        folder = Path(tempfile.mkdtemp(prefix="guide-shots-film-"))
        draft = FilmDraft(request, folder, source="")
        ending = "mp3" if request.talk else "webm"
        for number, (data, scene) in enumerate(
            zip(self._film["scenes"], self._scenes(), strict=True), 1
        ):
            clip = folder / f"{number}.{ending}"
            with clip.open("wb") as file:
                file.truncate(data["weight"])
            made = DraftScene(number, scene, clip, self._report(data))
            if "still" in data:
                made.still.write_bytes((MAKING / data["still"]).read_bytes())
            draft.scenes.append(made)
        told["on_done"](draft)
        return threading.Event()

    def _scenes(self) -> list[Scene]:
        return [
            Scene(
                data["start"],
                data["end"],
                tuple(FilmLine(*line) for line in data["lines"]),
                data["title"],
                data["about"],
            )
            for data in self._film["scenes"]
        ]

    @staticmethod
    def _report(data: dict[str, Any]) -> SceneReport:
        return SceneReport(
            tuple(Finding(LINE_NOT_HEARD, line) for line in data.get("unheard", []))
        )


class CannedTapes(AddTapesService):
    """Add Tapes whose sounds say what the fixtures' ``tapes.json`` says they do.

    Args:
        real: The running feature.
    """

    def __init__(self, real: AddTapesService) -> None:
        self.__dict__.update(real.__dict__)

    def is_ready(self) -> bool:
        return True

    def models(self) -> Models:
        return Models(_EARS, _WORDS)  # type: ignore[arg-type]

    def make(self, tapes: Any, **told: Any) -> threading.Event:
        """The tapes of the old notes, at once, the lines the file names heard otherwise."""
        heard = json.loads((MAKING / "tapes.json").read_text(encoding="utf-8"))
        folder = Path(tempfile.mkdtemp(prefix="guide-shots-tapes-"))
        draft = TapesDraft(folder)
        for old in tapes:
            lines = tuple(
                DraftLine(
                    line.letter,
                    line.text,
                    line.vi,
                    start=4.0 * at + 1,
                    end=4.0 * at + 3,
                    heard=heard.get(line.text, ""),
                )
                for at, line in enumerate(old.lines)
            )
            draft.tapes.append(TapeDraft(old, lines))
        told["on_done"](draft)
        return threading.Event()
