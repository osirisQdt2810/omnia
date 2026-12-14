"""Which of the head's files the model entries have reviewed (:class:`ReviewCoverage`).

One object is shared by every model entry of one gate run. The first entry that reads the PR
fixes the files this head needs reviewed (:meth:`ReviewCoverage.start`); each entry that
reviews records the files it covered (:meth:`ReviewCoverage.record`), and the files nobody has
covered yet (:attr:`ReviewCoverage.remaining`) are what the next model entry of the chain
reviews. Reviews posted on the head by an earlier run count too (:meth:`ReviewCoverage.absorb`).

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field


@dataclass
class ReviewCoverage:
    """The head's reviewable files and who reviewed which, in chain order."""

    #: The files this head needs reviewed; ``None`` until an entry has read the PR.
    files: tuple[str, ...] | None = None
    #: ``(path, why)`` for every changed file skipped by rule.
    skipped: tuple[tuple[str, str], ...] = ()
    #: The earlier head this review continues from (empty for a full review).
    since: str = ""
    #: ``{source: files it reviewed}``, in the order the sources reviewed.
    by_source: dict[str, tuple[str, ...]] = field(default_factory=dict)

    @property
    def started(self) -> bool:
        """Whether an entry has read the PR's files."""
        return self.files is not None

    def start(
        self, files: Sequence[str], skipped: Sequence[tuple[str, str]], since: str
    ) -> None:
        """Fix the files this head needs reviewed (once per run)."""
        self.files = tuple(files)
        self.skipped = tuple(skipped)
        self.since = since

    def record(self, source: str, paths: Sequence[str]) -> None:
        """Count ``paths`` as reviewed by ``source``."""
        known = set(self.files or ())
        done = [p for p in paths if p in known]
        self.by_source[source] = tuple(
            dict.fromkeys((*self.by_source.get(source, ()), *done))
        )

    def absorb(self, source: str, paths: Sequence[str] | None) -> None:
        """Count a review ``source`` posted on this head earlier (``None``: it covered every
        file); a source already counted is left as it is."""
        if source not in self.by_source:
            self.record(source, (self.files or ()) if paths is None else paths)

    @property
    def reviewed(self) -> tuple[str, ...]:
        """The files some source reviewed, in PR order."""
        done = {p for paths in self.by_source.values() for p in paths}
        return tuple(p for p in self.files or () if p in done)

    @property
    def remaining(self) -> tuple[str, ...]:
        """The files no source has reviewed yet, in PR order."""
        done = set(self.reviewed)
        return tuple(p for p in self.files or () if p not in done)

    def line(self) -> str:
        """``Reviewed X of Y files (by gemini: a, groq: b)``; empty before the start."""
        if self.files is None:
            return ""
        counts = ", ".join(
            f"{source}: {len(paths)}" for source, paths in self.by_source.items()
        )
        text = f"Reviewed {len(self.reviewed)} of {len(self.files)} files"
        if counts:
            text += f" (by {counts})"
        if self.since:
            text += f", changed since `{self.since[:7]}` or left unreviewed there"
        return text
