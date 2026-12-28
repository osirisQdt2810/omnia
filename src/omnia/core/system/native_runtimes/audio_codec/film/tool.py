"""Runs the film script in the ``audio`` runtime's venv (:class:`FilmTool`).

Slow (a film's sound takes seconds, its clips minutes): always off the Qt thread, with a
``cancelled`` it polls while the script runs. The script is told what to do by a JSON file and
answers through files, as the codec does (Windows would rewrite bytes on the standard streams).

Pure: no ``aqt``/``anki``; the runtime is injectable, so tests script the process.
"""

from __future__ import annotations

import json
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.audio_codec.transcoder import (
    SPEC,
    AudioCodecRuntime,
)

logger = get_logger("audio_codec")

_CLI_SCRIPT = Path(__file__).with_name("cli.py")

_FAILED = Text(
    "The file could not be read: {error}",
    "Không đọc được file: {error}",
)
#: What FFmpeg calls a file it knows no format of (the script says an error's type first).
_UNKNOWN_FORMAT = "InvalidDataError:"
_NOT_MEDIA = Text(
    "This file holds no film or sound that can be read. It may be damaged, or not finished "
    "downloading.",
    "File này không có phim hay âm thanh nào đọc được. Có thể nó bị hỏng, hoặc chưa tải xong.",
)


class FilmCancelledError(Exception):
    """The learner stopped the work."""


@dataclass(frozen=True)
class FilmTrack:
    """A sound or subtitle track of a film.

    Attributes:
        index: Its number in the file.
        kind: ``"audio"`` or ``"subtitle"``.
        codec: Its format (``"aac"``, ``"subrip"``).
        language: The language the file says it is in (``"eng"``), or ``""``.
        title: The name the file gives it, or ``""``.
        text: Whether it is a subtitle with words to read (not pictures of them).
    """

    index: int
    kind: str
    codec: str = ""
    language: str = ""
    title: str = ""
    text: bool = False


@dataclass(frozen=True)
class FilmInfo:
    """What a film file holds. ``video`` is its picture's track, or -1 for sound alone."""

    path: Path
    duration: float
    video: int = -1
    width: int = 0
    height: int = 0
    tracks: tuple[FilmTrack, ...] = ()

    @property
    def sounds(self) -> tuple[FilmTrack, ...]:
        """Its sound tracks."""
        return tuple(track for track in self.tracks if track.kind == "audio")

    @property
    def subtitles(self) -> tuple[FilmTrack, ...]:
        """Its subtitle tracks that hold words."""
        return tuple(track for track in self.tracks if track.text)


@dataclass(frozen=True)
class Picture:
    """How a clip's picture is written: at most ``width`` pixels wide, at quality ``crf`` (VP9's
    scale: lower is better and bigger)."""

    width: int
    crf: int


@dataclass(frozen=True)
class FilmClip:
    """One clip to cut: ``start`` to ``end`` seconds of the film, written to ``out``; a small
    JPEG of it goes to ``still`` when it is given and the clip has a picture."""

    start: float
    end: float
    out: Path
    still: Optional[Path] = None


@dataclass(frozen=True)
class SoundRequest:
    """One file whose sound is wanted as a 16 kHz mono WAV at ``wav`` (``track`` -1: its first;
    ``end`` None: to the end). The film's own sound frames are kept whole, so each edge may
    stand a frame (about 20 ms) outside."""

    film: Path
    wav: Path
    track: int = -1
    start: float = 0.0
    end: Optional[float] = None


@dataclass(frozen=True)
class SoundLevels:
    """How loud a sound is, step by step, in dBFS (-90: silence).

    Attributes:
        step: Seconds one level covers.
        whole: Every step's level.
        speech: The level of the band speech lives in (250 to 3400 Hz).
    """

    step: float = 0.02
    whole: tuple[int, ...] = ()
    speech: tuple[int, ...] = ()

    def between(self, start: float, end: float) -> tuple[int, ...]:
        """The speech band's levels from ``start`` to ``end`` seconds."""
        return self.speech[
            max(0, int(start / self.step)) : max(0, int(end / self.step))
        ]


class FilmTool:
    """Reads films and cuts clips from them, in the ``audio`` runtime's venv.

    Args:
        runtime: The codec runtime; the installed one by default.
        cancelled: Polled while the script runs; True stops it.
    """

    def __init__(
        self,
        runtime: Optional[AudioCodecRuntime] = None,
        *,
        cancelled: Callable[[], bool] = lambda: False,
    ) -> None:
        self._runtime = runtime or AudioCodecRuntime()
        self._cancelled = cancelled

    def is_installed(self) -> bool:
        """Whether the runtime it needs is installed on this computer."""
        return self._runtime.is_installed()

    def probe(self, film: Path) -> FilmInfo:
        """What ``film`` holds.

        Raises:
            ProviderError: The runtime is missing, or the file is not one FFmpeg reads.
        """
        found = self._run({"do": "probe", "film": str(film)}, answers=True)
        return FilmInfo(
            path=film,
            duration=found["duration"],
            video=found["video"],
            width=found["width"],
            height=found["height"],
            tracks=tuple(FilmTrack(**track) for track in found["tracks"]),
        )

    def subtitle(self, film: Path, track: int) -> list[tuple[float, float, str]]:
        """The rows of subtitle track ``track``: start, end, text."""
        rows = self._run(
            {"do": "subtitle", "film": str(film), "track": track}, answers=True
        )
        return [(float(start), float(end), str(text)) for start, end, text in rows]

    def sounds(
        self,
        requests: Sequence[SoundRequest],
        on_done: Callable[[int], None] = lambda _count: None,
    ) -> list[SoundLevels]:
        """Write each request's WAV; return each one's levels, in order.

        ``on_done`` is told how many are written so far, on the calling thread.
        """
        if not requests:
            return []
        with tempfile.TemporaryDirectory() as folder:
            levels = [
                Path(folder) / f"{number}.json" for number in range(len(requests))
            ]
            items = [
                {
                    "film": str(request.film),
                    "track": request.track,
                    "start": request.start,
                    "end": request.end,
                    "wav": str(request.wav),
                    "levels": str(path),
                }
                for request, path in zip(requests, levels, strict=True)
            ]
            self._run({"do": "sound", "items": items}, on_done=on_done)
            return [self._levels(path) for path in levels]

    def cut(
        self,
        film: FilmInfo,
        clips: Sequence[FilmClip],
        *,
        track: int,
        picture: Optional[Picture],
        on_done: Callable[[int], None] = lambda _count: None,
    ) -> None:
        """Write every clip: WebM with ``picture``, MP3 with None. ``track``: its sound."""
        if not clips:
            return
        self._run(
            {
                "do": "cut",
                "film": str(film.path),
                "video": film.video,
                "track": track,
                "picture": (
                    {"width": picture.width, "crf": picture.crf} if picture else None
                ),
                "clips": [
                    {
                        "start": clip.start,
                        "end": clip.end,
                        "out": str(clip.out),
                        "still": str(clip.still) if clip.still else None,
                    }
                    for clip in clips
                ],
            },
            on_done=on_done,
        )

    def stills(
        self,
        film: FilmInfo,
        count: int,
        on_still: Callable[[int, bytes], None] = lambda _number, _jpeg: None,
    ) -> bytes:
        """``count`` small pictures of ``film``, evenly spread, each told as it is ready with its
        number from 0, on the calling thread (a part of the film may have none).

        Returns:
            The one with the most to see, large; ``b""`` for a film with no picture to read.
        """
        if film.video < 0 or count < 1:
            return b""
        with tempfile.TemporaryDirectory() as folder:
            outs = [Path(folder) / f"{number}.jpg" for number in range(count)]
            large = Path(folder) / "large.jpg"
            self._run(
                {
                    "do": "stills",
                    "film": str(film.path),
                    "video": film.video,
                    "outs": [str(out) for out in outs],
                    "large": str(large),
                },
                on_done=lambda done: on_still(done - 1, outs[done - 1].read_bytes()),
            )
            return large.read_bytes() if large.exists() else b""

    def waves(self, films: Sequence[Path], bars: int) -> list[tuple[int, ...]]:
        """How loud each file is at ``bars`` moments evenly spread over it, 0 to 100."""
        if not films:
            return []
        found = self._run(
            {"do": "waves", "films": [str(film) for film in films], "bars": bars},
            answers=True,
        )
        return [tuple(int(level) for level in wave) for wave in found]

    @staticmethod
    def _levels(path: Path) -> SoundLevels:
        read = json.loads(path.read_text(encoding="utf-8"))
        return SoundLevels(read["step"], tuple(read["whole"]), tuple(read["speech"]))

    def _run(
        self,
        job: dict[str, Any],
        *,
        answers: bool = False,
        on_done: Callable[[int], None] = lambda _count: None,
    ) -> Any:
        """Run one job; its answer when it has one.

        Raises:
            FilmCancelledError: It was stopped.
            ProviderError: The runtime is missing, or the script failed (with its reason).
        """
        failure = ""

        def heard(line: str) -> None:
            nonlocal failure
            event = self._event(line)
            if "error" in event:
                failure = str(event["error"])
            elif isinstance(event.get("done"), int):
                on_done(event["done"])

        with tempfile.TemporaryDirectory() as folder:
            asked, answer = Path(folder) / "job.json", Path(folder) / "answer.json"
            if answers:
                job = {**job, "out": str(answer)}
            asked.write_text(json.dumps(job), encoding="utf-8")
            code, _output = self._runtime.manager.run_tool(
                SPEC,
                ["{python}", str(_CLI_SCRIPT), str(asked)],
                on_line=heard,
                cancelled=self._cancelled,
            )
            if self._cancelled():
                raise FilmCancelledError
            if failure.startswith(_UNKNOWN_FORMAT):
                logger.warning("film tool: %s", failure)
                raise ProviderError(_NOT_MEDIA.format())
            if code != 0:
                raise ProviderError(_FAILED.format(error=failure or f"exit {code}"))
            return json.loads(answer.read_text(encoding="utf-8")) if answers else None

    @staticmethod
    def _event(line: str) -> dict[str, Any]:
        """One line of the script's output; anything but its own JSON is FFmpeg talking."""
        try:
            event = json.loads(line)
        except ValueError:
            return {}
        return event if isinstance(event, dict) else {}
