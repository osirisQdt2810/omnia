"""What the window "Complete older scenes" asks (:class:`CompletingService`, glue)."""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text, message_of
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.quiz.completing.job import (
    Completed,
    CompletingJob,
    Progress,
    Writers,
)
from omnia.plugins.samples.sample.movie_listening.quiz.completing.older import (
    OlderScene,
    OlderScenes,
)


class CompletingService:
    """Finds what older scenes lack, writes it off the Qt thread, and saves it.

    Args:
        note_types: Where the feature is on.
        writers: Who writes a film's questions there; raises a ``ProviderError`` when no model
            is set up.
    """

    def __init__(self, note_types: Sequence[str], writers: Writers) -> None:
        self._older = OlderScenes(note_types)
        self._writers = writers

    def lacking(self) -> list[OlderScene]:
        """The scenes that lack something."""
        return self._older.lacking()

    def no_model(self, scenes: Sequence[OlderScene]) -> str:
        """Why no questions can be written for ``scenes`` (``""``: they can)."""
        try:
            for note_type in {scene.note_type for scene in scenes}:
                self._writers(note_type, "")
        except ProviderError as exc:
            return message_of(exc)
        return ""

    def start(
        self,
        scenes: Sequence[OlderScene],
        *,
        ipa: bool,
        questions: bool,
        on_progress: Progress,
        on_done: Callable[[Completed], None],
        on_failed: Callable[[Exception], None],
    ) -> threading.Event:
        """Write what ``scenes`` lack, then save it; the callbacks come on the Qt thread.

        Returns:
            The switch that stops the work: what is ready by then is saved.
        """
        stop = threading.Event()

        def told(stage: Text, done: int, total: int) -> None:
            anki_compat.run_on_main(lambda: on_progress(stage, done, total))

        job = CompletingJob(
            scenes,
            writers=self._writers if questions else None,
            ipa=ipa,
            progress=told,
            stopped=stop.is_set,
        )

        def save(done: Completed) -> None:
            if not done.values:
                on_done(done)
                return
            anki_compat.run_collection_op(
                lambda col: self._older.write(col, done.values),
                on_success=lambda _changes: on_done(done),
                on_failure=on_failed,
            )

        anki_compat.run_in_background(
            job.run, on_success=save, on_failure=on_failed, uses_collection=False
        )
        return stop
