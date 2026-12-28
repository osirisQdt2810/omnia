"""The running feature (:class:`AddFilmService`): its menu entry, its models, its background work.

The window (``gui/samples/sample/movie_listening/add_film``) asks and shows; everything it starts
runs through here: a film is probed and made off the Qt thread and off the collection's thread
(it takes minutes), and only :meth:`AddFilmService.add` writes, as one collection operation.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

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
)

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.stt.provider import STTProvider
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope

logger = get_logger("add_film")

#: Where the running service is kept, so the stop finds the one that started.
RUNNING = "add_film.service"
#: Scene Quiz's writer, by the name it publishes: ``(note type, film, check)``.
QUESTIONS = "scene_quiz.writer"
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
        self._window: Any = None

    # --- lifecycle ------------------------------------------------------------------------
    @staticmethod
    def running() -> Optional[AddFilmService]:
        """The service running now, or None: the feature is off."""
        found = services.lookup(RUNNING)
        return found if isinstance(found, AddFilmService) else None

    def start(self) -> None:
        """Offer Omnia · Add a film in Anki's Tools menu, with its shortcut."""
        keys = shortcut_label(MENU_SHORTCUT)
        self._action = anki_compat.add_tools_menu_action(
            Text(MENU.format(keys=keys), MENU.vi.format(keys=keys)),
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

    def open(self) -> None:
        """Show the window (the one already open, when there is one), over Anki's main one: it
        stays open while the learner goes on using Anki."""
        from omnia.gui.samples.sample.movie_listening.add_film import AddFilmWindow

        if self._window is None:
            self._window = AddFilmWindow(self, anki_compat.main_window())
            self._window.finished.connect(lambda _result: self._closed())
            # Anki does not finish closing a profile while a film is being made.
            SHUTDOWN.register(self._abandon)
        self._window.show()
        self._window.raise_()
        self._window.activateWindow()

    def _closed(self) -> None:
        self._window = None
        SHUTDOWN.unregister(self._abandon)

    def _abandon(self) -> None:
        """The profile is closing: stop the work and drop the scenes made."""
        if self._window is not None:
            self._window.abandon()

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

    def make(
        self,
        request: FilmRequest,
        *,
        on_progress: Callable[[Text, int, int], None],
        on_done: Callable[[FilmDraft], None],
        on_failed: Callable[[Exception], None],
    ) -> threading.Event:
        """Make the draft of ``request``, off the Qt thread; its callbacks come back on it.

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
