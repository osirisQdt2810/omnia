"""The running feature (:class:`AddTapesService`): its models, its background work, its window.

Everything the window (``gui/samples/sample/dictation_notebook/add_tapes``) starts runs through
here: the sounds are read and heard off the Qt thread and off the collection's, and only
:meth:`AddTapesService.add` writes, as one collection operation.
"""

from __future__ import annotations

import shutil
import tempfile
import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.shutdown import SHUTDOWN
from omnia.core.system.native_runtimes.audio_codec import AudioCodecRuntime
from omnia.core.system.native_runtimes.audio_codec.film import FilmTool
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.config import (
    AddTapesSettings,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (
    TapeDraft,
    TapesDraft,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.job import (
    Models,
    TapesJob,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.notes import (
    FIELDS,
    TapeNotes,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading import OldTape

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope

logger = get_logger("add_tapes")

#: Where the running service is kept, so the stop finds the one that started.
RUNNING = "add_tapes.service"


class AddTapesService:
    """Add Tapes while it is on.

    Args:
        ctx: The Sample Library's context.
        scope: Where the feature is on, and its settings.
        tool: Makes the tool that reads sounds, given what says "stop"; the real one by default.
    """

    #: The window open now, whichever service opened it: changing a setting starts another.
    _window: ClassVar[Any] = None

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
            settings if isinstance(settings, AddTapesSettings) else AddTapesSettings()
        )
        self._note_types = tuple(scope.entries)
        self._tool = tool

    # --- lifecycle ------------------------------------------------------------------------
    @staticmethod
    def running() -> Optional[AddTapesService]:
        """The service running now, or None: the feature is off."""
        found = services.lookup(RUNNING)
        return found if isinstance(found, AddTapesService) else None

    def start(self) -> None:
        """Be found by the sample's button."""
        services.provide(RUNNING, self)

    def stop(self) -> None:
        """Undo :meth:`start`. A window still open keeps its work: it holds this service."""
        if services.lookup(RUNNING) is self:
            services.revoke(RUNNING)

    def open(self) -> None:
        """Show the window (the one already open, when there is one) over Anki's main one."""
        from omnia.gui.samples.sample.dictation_notebook.add_tapes import AddTapesWindow

        window = self._window
        if window is None:
            window = AddTapesWindow(self, anki_compat.main_window())
            AddTapesService._window = window
            window.finished.connect(lambda _result: self._closed())
            # Anki does not finish closing a profile while tapes are being made.
            SHUTDOWN.register(self._abandon)
        window.show()
        window.raise_()
        window.activateWindow()

    def _closed(self) -> None:
        AddTapesService._window = None
        SHUTDOWN.unregister(self._abandon)

    def _abandon(self) -> None:
        """The profile is closing: stop the work and drop what was made."""
        if self._window is not None:
            self._window.abandon()

    # --- what the window asks --------------------------------------------------------------
    def current(self) -> AddTapesService:
        """The service as the settings have it now: a change of them starts a new one. This one
        while the feature is off."""
        return AddTapesService.running() or self

    @property
    def note_type(self) -> str:
        """The note type tapes are added as: the first it is on for that holds one, or ``""``."""
        for name in self._note_types:
            if set(FIELDS) <= set(anki_compat.note_type_field_names(name)):
                return name
        return ""

    def notes(self) -> TapeNotes:
        """Finds the old notes and writes the new ones."""
        return TapeNotes(self.note_type, self.settings.parent_deck)

    def found(self, deck: str) -> tuple[list[OldTape], int]:
        """The tapes the notes under ``deck`` hold that are not made yet, and how many are."""
        notes = self.notes()
        old, made = notes.old(deck), notes.made()
        new = [tape for tape in old if tape.slug not in made]
        return new, len(old) - len(new)

    def is_ready(self) -> bool:
        """Whether the codec the sounds are read with is installed."""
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

    def models(self) -> Models:
        """Who hears and who chooses, as the settings name them; None where there is nobody."""
        chosen, providers = self.settings, self._ctx.providers
        stt: Any = None
        llm: Any = None
        try:
            stt = providers.stt(
                provider=chosen.speech_provider,
                model=chosen.speech_model,
                mode=chosen.speech_mode,
            )
        except ProviderError as exc:
            logger.info("add_tapes: no speech model: %s", exc)
        try:
            llm = providers.llm(
                provider=chosen.text_provider,
                model=chosen.text_model,
                mode=chosen.text_mode,
            )
        except ProviderError as exc:
            logger.info("add_tapes: no text model: %s", exc)
        return Models(stt, llm, chosen.compare)

    # --- the work --------------------------------------------------------------------------
    def make(
        self,
        tapes: Sequence[OldTape],
        *,
        on_progress: Callable[[Text, int, int], None],
        on_done: Callable[[TapesDraft], None],
        on_failed: Callable[[Exception], None],
    ) -> threading.Event:
        """Make the draft of ``tapes``, off the Qt thread; its callbacks come back on it.

        Returns:
            The switch that stops the work: set it, and ``on_failed`` gets a
            :class:`~omnia.core.system.native_runtimes.audio_codec.film.FilmCancelledError`.
        """
        stop = threading.Event()
        folder = Path(tempfile.mkdtemp(prefix="omnia-tapes-"))
        job = TapesJob(
            tapes,
            Path(anki_compat.media_dir()),
            folder,
            self._tool(stop.is_set),
            self.models(),
            progress=lambda stage, done, total: anki_compat.run_on_main(
                lambda: on_progress(stage, done, total)
            ),
            cancelled=stop.is_set,
        )

        def failed(exc: Exception) -> None:
            shutil.rmtree(folder, ignore_errors=True)
            on_failed(exc)

        anki_compat.run_in_background(
            job.run, on_success=on_done, on_failure=failed, uses_collection=False
        )
        return stop

    def add(
        self,
        deck: str,
        tapes: Sequence[TapeDraft],
        on_done: Callable[[int], None],
        on_failed: Callable[[Exception], None],
    ) -> None:
        """Add the tapes made from ``deck``, one undo step; ``on_done`` gets how many."""
        notes = self.notes()
        anki_compat.run_collection_op(
            lambda col: notes.write(col, deck, tapes),
            on_success=lambda _changes: on_done(notes.added),
            on_failure=on_failed,
        )
