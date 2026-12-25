"""What the sound check found about one scene (:class:`SceneReport`). Pure."""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass

from omnia.core.language.i18n import Text, join


@dataclass(frozen=True)
class Finding:
    """One thing found.

    Attributes:
        what: It, as a :class:`Text` pair.
        line: The line it is about (its position in the scene), or -1: the whole scene.
        fails: Whether the scene should not be added as it is.
    """

    what: Text
    line: int = -1
    fails: bool = False


@dataclass(frozen=True)
class SceneReport:
    """Everything found about one scene; nothing found: it is good to study."""

    findings: tuple[Finding, ...] = ()

    @property
    def failed(self) -> bool:
        """Whether the scene should not be added without the learner's say."""
        return any(finding.fails for finding in self.findings)

    @property
    def flagged(self) -> bool:
        """Whether there is something to look at."""
        return bool(self.findings)

    def adding(self, findings: Iterable[Finding]) -> SceneReport:
        """The report with more findings."""
        return SceneReport((*self.findings, *findings))

    def without_lines(self, heard: Collection[int]) -> SceneReport:
        """The report without what was said against the lines ``heard``: a model made their
        words out, however quiet they are."""
        return SceneReport(tuple(f for f in self.findings if f.line not in heard))

    def by_line(self) -> dict[int, Text]:
        """What each line has against it, by its position in the scene."""
        said: dict[int, list[Text]] = {}
        for finding in self.findings:
            if finding.line >= 0:
                said.setdefault(finding.line, []).append(finding.what)
        return {line: join("; ", texts) for line, texts in said.items()}

    @property
    def reasons(self) -> list[Text]:
        """What is wrong with the scene as a whole, what fails it first."""
        whole = [finding for finding in self.findings if finding.line < 0]
        return [f.what for f in sorted(whole, key=lambda finding: not finding.fails)]
