"""The shelf while Add a Film is on (:class:`ShelfService`): its menu entry, its window, and the
pictures of the films, made off the Qt thread and off the collection's."""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Optional, Union

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.shutdown import SHUTDOWN
from omnia.core.system.native_runtimes.audio_codec.film import FilmTool
from omnia.plugins.samples.sample.movie_listening.add_film.shelf.collected import (
    FilmShelf,
    ShelvedFilm,
)

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (
        FilmDraft,
    )
    from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
        AddFilmService,
    )

logger = get_logger("add_film")

#: Where the running service is kept: Add a film asks for it by this name.
SHELF = "add_film.shelf"

#: Its entry in Anki's Tools menu, under Add a film's.
MENU = Text("Omnia · My films", "Omnia · Phim của tôi")

#: A film's picture: a JPEG, or how loud its sound is at evenly spread moments.
Cover = Union[bytes, tuple[int, ...]]


class ShelfService:
    """Shows the films the collection has.

    Args:
        note_types: Those Add a Film is on for.
        maker: Add a Film, which makes new ones and keeps those not added yet.
        tool: Makes the film tool, given what says "stop"; the real one by default.
    """

    #: Stills looked at for one picture, and bars in a podcast's wave.
    LOOKED_AT: ClassVar[int] = 3
    BARS: ClassVar[int] = 40

    #: The window open now, whichever service opened it.
    _window: ClassVar[Any] = None
    #: The pictures made since Anki started, by their clip.
    _covers: ClassVar[dict[str, Cover]] = {}

    def __init__(
        self,
        note_types: Sequence[str],
        maker: AddFilmService,
        tool: Callable[[Callable[[], bool]], FilmTool] = lambda cancelled: FilmTool(
            cancelled=cancelled
        ),
    ) -> None:
        self._shelf = FilmShelf(note_types)
        self._maker = maker
        self._tool = tool
        self._action: Any = None

    # --- lifecycle ------------------------------------------------------------------------
    @staticmethod
    def running() -> Optional[ShelfService]:
        """The service running now, or None: the feature is off."""
        found = services.lookup(SHELF)
        return found if isinstance(found, ShelfService) else None

    def start(self) -> None:
        """Offer Omnia · My films in Anki's Tools menu."""
        self._action = anki_compat.add_tools_menu_action(MENU, lambda _on: self.open())
        services.provide(SHELF, self)

    def stop(self) -> None:
        """Undo :meth:`start`. A window still open holds this service."""
        if services.lookup(SHELF) is self:
            services.revoke(SHELF)
        anki_compat.remove_tools_menu_action(self._action)
        self._action = None

    def open(self) -> None:
        """Show the shelf as the collection is now, over Anki's main window."""
        from omnia.gui.samples.sample.movie_listening.my_films import ShelfWindow

        window = self._window
        if window is None:
            window = ShelfWindow(self, anki_compat.main_window())
            ShelfService._window = window
            window.finished.connect(lambda _result: self._closed())
            SHUTDOWN.register(self._abandon)
        window.look()
        window.show()
        window.raise_()
        window.activateWindow()

    def _closed(self) -> None:
        ShelfService._window = None
        SHUTDOWN.unregister(self._abandon)

    def _abandon(self) -> None:
        if self._window is not None:
            self._window.abandon()

    # --- what the window asks --------------------------------------------------------------
    def waiting(self) -> list[FilmDraft]:
        """The films whose scenes are made and not added yet."""
        return list(self._maker.waiting)

    def add(self) -> None:
        """Open Add a film."""
        self._maker.current().open()

    def go_on(self, name: str) -> None:
        """Open the scenes of the film ``name``, made and not added yet, in Add a film."""
        self._maker.current().open(name)

    def drop(self, name: str) -> None:
        """Throw away the scenes of the film ``name``, not added yet."""
        self._maker.waiting.drop(name)

    def read(
        self,
        on_done: Callable[[list[ShelvedFilm]], None],
        on_failed: Callable[[Exception], None],
    ) -> None:
        """The films in the collection, read off the Qt thread."""
        anki_compat.run_in_background(
            self._shelf.read, on_success=on_done, on_failure=on_failed
        )

    def covers(
        self,
        films: Sequence[ShelvedFilm],
        on_cover: Callable[[str, Cover], None],
    ) -> threading.Event:
        """The pictures of ``films``, each told with its film's name as it is ready. A film whose
        clip is gone, or cannot be read, has none.

        Returns:
            The switch that stops the work.
        """
        stop = threading.Event()
        folder = Path(anki_compat.media_dir())
        tool = self._tool(stop.is_set)

        def tell(name: str, cover: Cover) -> None:
            anki_compat.run_on_main(
                lambda: None if stop.is_set() else on_cover(name, cover)
            )

        def work() -> None:
            for film in films:
                if stop.is_set():
                    return
                cover = self._covers.get(film.cover) or self._cover(tool, folder, film)
                if cover:
                    self._covers[film.cover] = cover
                    tell(film.name, cover)

        anki_compat.run_in_background(
            work,
            on_success=lambda _none: None,
            on_failure=lambda exc: logger.info("add_film: no pictures: %s", exc),
            uses_collection=False,
        )
        return stop

    def _cover(self, tool: FilmTool, folder: Path, film: ShelvedFilm) -> Cover:
        clip = folder / film.cover
        if not film.cover or not clip.is_file():
            return b""
        try:
            if film.talk:
                return next(iter(tool.waves([clip], self.BARS)), ())
            return tool.stills(tool.probe(clip), self.LOOKED_AT)
        except (ProviderError, OSError) as exc:
            logger.info("add_film: no picture of %s: %s", film.cover, exc)
            return b""
