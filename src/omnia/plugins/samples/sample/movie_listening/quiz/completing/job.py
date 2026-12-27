"""The work on scenes that lack something (:class:`CompletingJob`). Pure; off the Qt thread.

What is ready is never lost: a model that fails half way, or a learner who presses Stop, leaves
the scenes written so far to be saved.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from itertools import groupby

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text, message_of
from omnia.plugins.samples.sample.movie_listening.quiz.completing.older import (
    IPA,
    QUIZ,
    TALK,
    OlderScene,
)
from omnia.plugins.samples.sample.movie_listening.scene.writing import (
    QuestionWriter,
    SpokenIpa,
)

SAYING = Text("Looking up how each word is said", "Đang tra cách đọc từng từ")
ASKING = Text("Writing the questions", "Đang viết câu hỏi")

#: Told the stage, how much of it is done, and out of how much.
Progress = Callable[[Text, int, int], None]
#: ``(note type, film)`` → who writes the questions there.
Writers = Callable[[str, str], QuestionWriter]


@dataclass
class Completed:
    """What was written.

    Attributes:
        values: ``{note id: {field: value}}``.
        asked: How many scenes got questions, and ``without``: how many got none good enough.
        problem: Why it ended early (``""``: it did not).
    """

    values: dict[int, dict[str, str]] = field(default_factory=dict)
    asked: int = 0
    without: int = 0
    problem: str = ""

    def add(self, note_id: int, **written: str) -> None:
        """Keep what is not empty."""
        kept = {name: value for name, value in written.items() if value}
        if kept:
            self.values.setdefault(note_id, {}).update(kept)


class CompletingJob:
    """Writes what ``scenes`` lack.

    Args:
        scenes: The scenes.
        writers: Who writes a film's questions; None: none are to be written.
        ipa: Whether to write how the words are said.
        progress: Told where the work is, on the calling thread.
        stopped: Polled before each request; True ends the work.
    """

    def __init__(
        self,
        scenes: Sequence[OlderScene],
        *,
        writers: Writers | None,
        ipa: bool,
        progress: Progress = lambda _stage, _done, _all: None,
        stopped: Callable[[], bool] = lambda: False,
    ) -> None:
        self._scenes = scenes
        self._writers = writers
        self._ipa = ipa
        self._progress = progress
        self._stopped = stopped

    def run(self) -> Completed:
        """What was written, whole or as far as it went."""
        done = Completed()
        if self._ipa:
            self._say(done)
        if self._writers is not None:
            self._ask(done, self._writers)
        return done

    def _say(self, done: Completed) -> None:
        wanted = [scene for scene in self._scenes if IPA in scene.lacks]
        said = SpokenIpa()
        for number, scene in enumerate(wanted, 1):
            if self._stopped():
                return
            done.add(scene.note_id, IPA=said.field(scene.text.lines))
            self._progress(SAYING, number, len(wanted))

    def _ask(self, done: Completed, writers: Writers) -> None:
        wanted = [scene for scene in self._scenes if scene.asks]
        self._progress(ASKING, 0, len(wanted))
        finished = 0
        for (note_type, film), group in groupby(
            wanted, key=lambda scene: (scene.note_type, scene.film)
        ):
            scenes = list(group)
            for at in range(0, len(scenes), QuestionWriter.BATCH):
                if self._stopped():
                    return
                batch = scenes[at : at + QuestionWriter.BATCH]
                try:
                    written = writers(note_type, film).write([s.text for s in batch])
                except ProviderError as exc:
                    done.problem = message_of(exc)
                    return
                for scene, asked in zip(batch, written, strict=True):
                    done.add(
                        scene.note_id,
                        **{QUIZ: asked.quiz_field, TALK: asked.talk.field},
                    )
                    if QUIZ in scene.lacks:
                        done.asked += bool(asked.questions)
                        done.without += not asked.questions
                finished += len(batch)
                self._progress(ASKING, finished, len(wanted))
