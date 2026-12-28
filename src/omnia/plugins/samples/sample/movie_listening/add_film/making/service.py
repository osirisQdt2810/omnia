"""The running feature (:class:`AddFilmService`): its menu entry, its models, its background work.

The window (``gui/samples/sample/movie_listening/add_film``) asks and shows; everything it starts
runs through here: a film is probed and made off the Qt thread and off the collection's thread
(it takes minutes), and only :meth:`AddFilmService.add` writes, as one collection operation.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Optional, TypeVar

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text, message_of, shortcut_label
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.shutdown import SHUTDOWN
from omnia.core.system.native_runtimes.audio_codec import AudioCodecRuntime
from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo, FilmTool
from omnia.plugins.samples.sample.movie_listening.add_film.config import (
    AddFilmSettings,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (
    DraftScene,
    FilmDraft,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.job import (
    FilmJob,
    Questions,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.notes import (
    FIELDS,
    FilmNotes,
    deck_of,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    FilmRequest,
    LineSource,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.sources import (
    SourceReader,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.waiting import (
    WaitingFilms,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import FilmLine

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.stt.provider import STTProvider
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope

logger = get_logger("add_film")

T = TypeVar("T")

#: Where the running service is kept, so the stop finds the one that started.
RUNNING = "add_film.service"
#: Scene Quiz's writer, by the name it publishes: ``(note type, film, check)``.
QUESTIONS = "scene_quiz.writer"
#: My films, by the name its service is kept under.
SHELF = "add_film.shelf"
#: Its entry in Anki's Tools menu, which holds other add-ons' too: it says whose it is.
MENU = Text("Omnia · Add a film ({keys})", "Omnia · Thêm phim ({keys})")
MENU_SHORTCUT = "Ctrl+Shift+F"


class AddFilmService:
    """Add a Film while it is on.

    Args:
        ctx: The Sample Library's context.
        scope: Where the feature is on, and its settings.
        tool: Makes the film tool, given what says "stop"; the real one by default.
    """

    #: The window open now, whichever service opened it: changing a setting starts another.
    _window: ClassVar[Any] = None
    #: The films whose scenes are made and not added yet, whichever service made them.
    waiting: ClassVar[WaitingFilms] = WaitingFilms()

    def __init__(
        self,
        ctx: PluginContext,
        scope: FeatureScope,
        tool: Callable[[Callable[[], bool]], FilmTool] = lambda cancelled: FilmTool(
            cancelled=cancelled
        ),
    ) -> None:
        self._ctx = ctx
        settings = scope.settings
        self.settings = (
            settings if isinstance(settings, AddFilmSettings) else AddFilmSettings()
        )
        self._note_types = tuple(scope.entries)
        self._tool = tool
        self._action: Any = None

    # --- lifecycle ------------------------------------------------------------------------
    @staticmethod
    def running() -> Optional[AddFilmService]:
        """The service running now, or None: the feature is off."""
        found = services.lookup(RUNNING)
        return found if isinstance(found, AddFilmService) else None

    def start(self) -> None:
        """Offer Omnia · Add a film in Anki's Tools menu, with its shortcut."""
        self._action = anki_compat.add_tools_menu_action(
            MENU.format(keys=shortcut_label(MENU_SHORTCUT)),
            lambda _on: self.open(),
            shortcut=MENU_SHORTCUT,
        )
        services.provide(RUNNING, self)

    def stop(self) -> None:
        """Undo :meth:`start`. A window still open keeps its work: it holds this service."""
        if services.lookup(RUNNING) is self:
            services.revoke(RUNNING)
        anki_compat.remove_tools_menu_action(self._action)
        self._action = None

    def open(self, waiting: str = "") -> None:
        """Show the window (the one already open, when there is one), over Anki's main one: it
        stays open while the learner goes on using Anki.

        Args:
            waiting: The film whose scenes, made and not added yet, to show in it.
        """
        from omnia.gui.samples.sample.movie_listening.add_film import AddFilmWindow

        window = self._window
        if window is None:
            window = AddFilmWindow(self, anki_compat.main_window())
            AddFilmService._window = window
            window.finished.connect(lambda _result: self._closed())
            # Anki does not finish closing a profile while a film is being made.
            SHUTDOWN.register(self._abandon)
        if waiting:
            window.go_on(waiting)
        window.show()
        window.raise_()
        window.activateWindow()

    def _closed(self) -> None:
        AddFilmService._window = None
        SHUTDOWN.unregister(self._abandon)

    def _abandon(self) -> None:
        """The profile is closing: stop the work."""
        if self._window is not None:
            self._window.abandon()

    @staticmethod
    def open_shelf() -> None:
        """Show My films."""
        shelf = services.lookup(SHELF)
        if shelf is not None:
            shelf.open()

    def put_aside(self, draft: FilmDraft) -> None:
        """Keep the scenes of ``draft`` on the shelf, until they are added or the profile
        closes."""
        self.waiting.put(draft)
        SHUTDOWN.register(self.waiting.clear)

    # --- what the window asks --------------------------------------------------------------
    @property
    def note_type(self) -> str:
        """The note type scenes are added as: the first it is on for that holds a scene, or
        ``""``."""
        for name in self._note_types:
            if set(FIELDS) <= set(anki_compat.note_type_field_names(name)):
                return name
        return ""

    def is_ready(self) -> bool:
        """Whether the codec a film is read with is installed."""
        return self._tool(lambda: False).is_installed()

    def install_codec(
        self, on_done: Callable[[], None], on_failed: Callable[[Exception], None]
    ) -> None:
        """Install the codec (about 40 MB), off the Qt thread."""
        anki_compat.run_in_background(
            lambda: AudioCodecRuntime().install(),
            on_success=lambda _none: on_done(),
            on_failure=on_failed,
            uses_collection=False,
        )

    def speech_model(self) -> tuple[Optional[STTProvider], str]:
        """The speech model the settings name and ``""``, or None and why there is none."""
        chosen = self.settings
        try:
            return (
                self._ctx.providers.stt(
                    provider=chosen.speech_provider,
                    model=chosen.speech_model,
                    mode=chosen.speech_mode,
                ),
                "",
            )
        except ProviderError as exc:
            return None, message_of(exc)

    def text_model(self) -> tuple[Any, str]:
        """The text model the settings name and ``""``, or None and why there is none."""
        chosen = self.settings
        try:
            return (
                self._ctx.providers.llm(
                    provider=chosen.text_provider,
                    model=chosen.text_model,
                    mode=chosen.text_mode,
                ),
                "",
            )
        except ProviderError as exc:
            return None, message_of(exc)

    def _questions(self) -> Optional[Questions]:
        """Who writes the questions of the new scenes: Scene Quiz, where it is on."""
        writer = services.lookup(QUESTIONS)
        note_type = self.note_type
        if not callable(writer) or not note_type:
            return None
        return lambda film, check: writer(note_type, film, check)

    @property
    def asks(self) -> bool:
        """Whether somebody writes questions about the new scenes."""
        return self._questions() is not None

    def current(self) -> AddFilmService:
        """The service as the settings have it now: a change of them starts a new one. This one
        while the feature is off."""
        return AddFilmService.running() or self

    def known(self, slug: str) -> int:
        """How many scenes of the film ``slug`` the collection already has."""
        note_type = self.note_type
        return len(FilmNotes(note_type).known(slug)) if note_type else 0

    def deck(self, name: str) -> str:
        """The deck the scenes of the film ``name`` go to."""
        note_type, parent = self.note_type, self.settings.parent_deck
        if not note_type:
            return deck_of(name, parent)
        return FilmNotes(note_type, parent).deck(name)

    # --- the work --------------------------------------------------------------------------
    def probe(
        self,
        film: Path,
        on_done: Callable[[FilmInfo], None],
        on_failed: Callable[[Exception], None],
    ) -> None:
        """What ``film`` holds, off the Qt thread."""
        tool = self._tool(lambda: False)
        anki_compat.run_in_background(
            lambda: tool.probe(film),
            on_success=on_done,
            on_failure=on_failed,
            uses_collection=False,
        )

    def stills(
        self,
        film: FilmInfo,
        count: int,
        *,
        on_still: Callable[[int, bytes], None],
        on_large: Callable[[bytes], None],
    ) -> threading.Event:
        """Small pictures of ``film``, told one by one as :meth:`FilmTool.stills` has them, then
        one large, off the Qt thread. They are only to look at: none come when they cannot be
        made, and nothing waits for them.

        Returns:
            The switch that stops the work.
        """
        stop = threading.Event()
        tool = self._tool(stop.is_set)
        self._look(
            stop,
            lambda: tool.stills(
                film, count, lambda n, jpeg: self._told(on_still, n, jpeg, unless=stop)
            ),
            on_large,
        )
        return stop

    def waves(
        self,
        sounds: Sequence[Path],
        bars: int,
        on_done: Callable[[list[tuple[int, ...]]], None],
    ) -> threading.Event:
        """How loud each of ``sounds`` is, in ``bars`` bars, as :meth:`stills`."""
        stop = threading.Event()
        tool = self._tool(stop.is_set)
        self._look(stop, lambda: tool.waves(sounds, bars), on_done)
        return stop

    def lines(
        self,
        film: Path,
        source: LineSource,
        on_done: Callable[[list[FilmLine]], None],
    ) -> threading.Event:
        """The lines of a subtitle, to count them before anything is made, as :meth:`stills`."""
        stop = threading.Event()
        reader = SourceReader(self._tool(stop.is_set))
        self._look(stop, lambda: reader.read(film, source), on_done)
        return stop

    @staticmethod
    def _told(
        tell: Callable[..., None],
        *what: Any,
        unless: Optional[threading.Event] = None,
    ) -> None:
        """Call ``tell`` with ``what`` on the Qt thread, ``unless`` it is stopped by then."""
        anki_compat.run_on_main(
            lambda: None if unless is not None and unless.is_set() else tell(*what)
        )

    @staticmethod
    def _look(
        stop: threading.Event, op: Callable[[], T], on_done: Callable[[T], None]
    ) -> None:
        """Run ``op``, whose result is only looked at: a failure is logged and nothing more."""

        def failed(exc: Exception) -> None:
            if not stop.is_set():
                logger.info("add_film: nothing to show: %s", exc)

        anki_compat.run_in_background(
            op,
            on_success=lambda found: None if stop.is_set() else on_done(found),
            on_failure=failed,
            uses_collection=False,
        )

    def make(
        self,
        request: FilmRequest,
        *,
        on_progress: Callable[[Text, int, int], None],
        on_done: Callable[[FilmDraft], None],
        on_failed: Callable[[Exception], None],
        on_still: Callable[[bytes], None] = lambda _jpeg: None,
    ) -> threading.Event:
        """Make the draft of ``request``, off the Qt thread; its callbacks come back on it.

        ``on_still`` gets a small picture of the scene at hand, as its clip is cut and checked.

        Returns:
            The switch that stops the work: set it, and ``on_failed`` gets a
            :class:`~omnia.core.system.native_runtimes.audio_codec.film.FilmCancelledError`.
        """
        stop = threading.Event()
        stt, _why = self.speech_model()
        llm, _why = self.text_model()
        job = FilmJob(
            request,
            self._tool(stop.is_set),
            stt=stt,
            llm=llm,
            questions=self._questions(),
            progress=lambda stage, done, total: anki_compat.run_on_main(
                lambda: on_progress(stage, done, total)
            ),
            pictured=lambda still: self._told(on_still, still.read_bytes()),
            cancelled=stop.is_set,
        )
        anki_compat.run_in_background(
            job.run,
            on_success=on_done,
            on_failure=on_failed,
            uses_collection=False,
        )
        return stop

    def add(
        self,
        draft: FilmDraft,
        scenes: Sequence[DraftScene],
        on_done: Callable[[int], None],
        on_failed: Callable[[Exception], None],
    ) -> None:
        """Add ``scenes`` to the film's deck, one undo step; ``on_done`` gets how many."""
        notes = FilmNotes(self.note_type, self.settings.parent_deck)
        anki_compat.run_collection_op(
            lambda col: notes.write(col, draft, scenes),
            on_success=lambda _changes: on_done(notes.added),
            on_failure=on_failed,
        )
