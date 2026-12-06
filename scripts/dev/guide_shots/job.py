"""What the host asks the driver to shoot, and what the driver reports back.

The host CLI and the driver add-on run in two processes and two interpreters (the dev venv and
Anki's own), so they talk through two small JSON files in the scratch folder: the
:class:`RunJob` the host writes before launching Anki, and the :class:`RunReport` the driver
writes before quitting it. Both shapes live here, once, so neither side can drift.

Pure: stdlib only.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

#: The environment variable that carries the job file's path into Anki. Read only by the
#: driver add-on, which only exists inside a scratch Anki base.
JOB_ENV = "OMNIA_GUIDE_SHOTS"


@dataclass(frozen=True)
class RunJob:
    """One run: which guides, in which languages and themes, written where.

    Attributes:
        guides: The guides whose shot lists run, in order.
        langs: The languages taken (each shot keeps only those it lists).
        themes: The themes taken.
        out: The folder the pictures are written under, at their repo-relative paths.
        report: Where the driver writes its :class:`RunReport`.
        lists: The folder the shot lists are read from (``""``: the shipped ``lists/``).
    """

    guides: tuple[str, ...]
    langs: tuple[str, ...]
    themes: tuple[str, ...]
    out: str
    report: str
    lists: str = ""

    def write(self, path: Path) -> None:
        """Save the job as JSON at ``path``."""
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    @classmethod
    def read(cls, path: Path) -> RunJob:
        """The job saved at ``path``."""
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            guides=tuple(data["guides"]),
            langs=tuple(data["langs"]),
            themes=tuple(data["themes"]),
            out=str(data["out"]),
            report=str(data["report"]),
            lists=str(data.get("lists", "")),
        )


@dataclass(frozen=True)
class ShotResult:
    """One picture written, or the reason it was not.

    Attributes:
        guide: The guide it belongs to.
        path: Its repo-relative path (``docs/guidance/…/05-result.vi.png``).
        size: Its size in bytes (0 when it failed).
        width / height: Its size in pixels (0 when it failed).
        error: Why it failed, or ``""``; a picture over the budget is written AND failed.
    """

    guide: str
    path: str
    size: int = 0
    width: int = 0
    height: int = 0
    error: str = ""


@dataclass
class RunReport:
    """Every picture of a run, as the driver saw it."""

    results: list[ShotResult] = field(default_factory=list)
    #: A failure that stopped the run before every shot was taken, or ``""``.
    fatal: str = ""

    @property
    def failed(self) -> list[ShotResult]:
        """The pictures that failed."""
        return [result for result in self.results if result.error]

    def write(self, path: Path) -> None:
        """Save the report as JSON at ``path``."""
        data = {"fatal": self.fatal, "results": [asdict(r) for r in self.results]}
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    @classmethod
    def read(cls, path: Path) -> RunReport:
        """The report saved at ``path``."""
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            results=[ShotResult(**item) for item in data.get("results", [])],
            fatal=str(data.get("fatal", "")),
        )
