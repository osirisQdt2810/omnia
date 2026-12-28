"""What there is to see of a film before anything is made (:class:`FilmPictures`).

A few small stills, one of them large, or the wave of a podcast: they come when they are ready, one
by one, and nothing waits for them.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo
from omnia.gui.shell.kit.maker import as_data_url

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
        AddFilmService,
    )

JPEG = "image/jpeg"


class FilmPictures:
    """Has the stills and the waves made, and hands them to the page.

    Args:
        service: The running feature: makes them off the Qt thread.
        tell: Hands the page one thing: its topic, and what it is.
    """

    #: Stills in the strip; bars in an episode's wave, and in the wave of one part.
    STRIP: ClassVar[int] = 8
    BARS: ClassVar[int] = 96
    BARS_OF_ONE: ClassVar[int] = 32

    def __init__(
        self, service: AddFilmService, tell: Callable[[str, Any], None]
    ) -> None:
        self._service = service
        self._tell = tell
        self._under_way: list[threading.Event] = []

    def of_film(self, film: FilmInfo) -> None:
        """Show what ``film`` looks like, in the place of the one before."""
        self.stop()
        self._tell("film", None)
        if film.video < 0:
            self._under_way.append(
                self._service.waves(
                    [film.path],
                    self.BARS,
                    lambda waves: self._tell("wave", waves[0] if waves else ()),
                )
            )
            return
        self._under_way.append(
            self._service.stills(
                film,
                self.STRIP,
                on_still=lambda number, jpeg: self._tell(
                    "still", {"number": number, "src": as_data_url(jpeg, JPEG)}
                ),
                on_large=lambda jpeg: self._tell("large", as_data_url(jpeg, JPEG)),
            )
        )

    def of_scenes(self, scenes: Sequence[tuple[int, Path, Path]]) -> None:
        """Show the scenes made: ``(number, clip, still)``, a wave for a clip with no still."""
        self.stop()
        unseen: list[tuple[int, Path]] = []
        stills: dict[int, str] = {}
        for number, clip, still in scenes:
            try:
                stills[number] = as_data_url(still.read_bytes(), JPEG)
            except OSError:
                unseen.append((number, clip))
        if stills:
            self._tell("scenes", {"stills": stills})
        sounds = [(number, clip) for number, clip in unseen if clip.suffix == ".mp3"]
        if sounds:
            self._under_way.append(
                self._service.waves(
                    [clip for _number, clip in sounds],
                    self.BARS_OF_ONE,
                    lambda waves: self._tell(
                        "scenes",
                        {
                            "waves": {
                                number: wave
                                for (number, _clip), wave in zip(
                                    sounds, waves, strict=False
                                )
                            }
                        },
                    ),
                )
            )

    def stop(self) -> None:
        """Make no more of them."""
        for stop in self._under_way:
            stop.set()
        self._under_way.clear()
