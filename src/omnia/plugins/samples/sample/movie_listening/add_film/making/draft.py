"""The scenes made and checked, before anything is in the collection (:class:`FilmDraft`). Pure."""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.movie_listening.add_film.checking import SceneReport
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    FilmRequest,
)
from omnia.plugins.samples.sample.movie_listening.add_film.scenes import Scene
from omnia.plugins.samples.sample.movie_listening.scene.writing import Asked

TOO_LITTLE = Text("very little is said in it", "có rất ít lời thoại")


@dataclass(frozen=True)
class DraftScene:
    """One scene, its clip, and what the sound check says of it.

    Attributes:
        number: Its place in the film, from 1.
        scene: Its times (in seconds of the film) and lines.
        clip: The clip's file, in the draft's folder.
        report: What the check found.
        asked: The questions about it, and what a chat opens with.
    """

    number: int
    scene: Scene
    clip: Path
    report: SceneReport
    asked: Asked = field(default_factory=Asked)

    @property
    def still(self) -> Path:
        """Its picture beside the clip; a scene of sound alone, or a slow film's, has none."""
        return self.clip.with_suffix(".jpg")

    @property
    def offered(self) -> bool:
        """Whether it starts ticked: its sound passed and there is something to study."""
        return not self.report.failed and not self.scene.too_little

    @property
    def reasons(self) -> list[Text]:
        """Why it does not start ticked, or what to look at in the whole scene."""
        little = [TOO_LITTLE] if self.scene.too_little else []
        return [*self.report.reasons, *little]


@dataclass
class FilmDraft:
    """A film's scenes, waiting for the learner's yes.

    Attributes:
        request: What was asked for.
        folder: The clips' folder, the draft's own: :meth:`discard` deletes it.
        source: Who wrote the lines, as the notes say it.
        scenes: The scenes, in film order.
        remarks: What the learner should know of the film as a whole.
    """

    request: FilmRequest
    folder: Path
    source: str = ""
    scenes: list[DraftScene] = field(default_factory=list)
    remarks: list[Text] = field(default_factory=list)

    @property
    def megabytes(self) -> float:
        """What every clip weighs together."""
        return self.weight(self.scenes)

    @staticmethod
    def weight(scenes: list[DraftScene]) -> float:
        """What the clips of ``scenes`` weigh, in MB."""
        return sum(s.clip.stat().st_size for s in scenes if s.clip.exists()) / 1e6

    def discard(self) -> None:
        """Delete the clips; the collection's own copies are elsewhere."""
        shutil.rmtree(self.folder, ignore_errors=True)
