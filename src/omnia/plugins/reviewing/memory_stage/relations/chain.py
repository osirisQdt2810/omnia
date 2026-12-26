"""Which card of a note waits for which: the unlock chain of one note type (ADR-091).

Pure: no ``aqt``/``anki`` imports. Each card template may name the template it ``unlocks_after``;
its card in a note is locked until that note's card of the named template is secure. A template
that names none is always open. A template may wait for a whole SERIES instead, templates that
differ only in their number (``"Question *"``: Question 1, Question 2 and so on): it opens once
every card of the series that the note has is secure, those the learner suspended left out
(:mod:`.sweep`). The chain is per note type and set in Memory Stages' settings, where a cycle or a
missing template blocks Save.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Optional

from omnia.plugins.reviewing.memory_stage.asking.template_spec import TemplateSpec

#: What stands for the number in the name of a series.
ANY_NUMBER = "*"


@dataclass(frozen=True)
class UnlockChain:
    """``dependent template -> its prerequisite template, or series``, for one note type."""

    after: Mapping[str, str] = field(default_factory=dict)

    @classmethod
    def of(cls, specs: Mapping[str, TemplateSpec]) -> UnlockChain:
        """The chain the specs name (a template naming itself is left out)."""
        return cls(
            {
                name: spec.unlocks_after
                for name, spec in specs.items()
                if spec.unlocks_after and spec.unlocks_after != name
            }
        )

    def prerequisite(self, template: str) -> Optional[str]:
        """The template, or the series, that ``template`` waits for; None: always open."""
        return self.after.get(template)

    def waits_for(self, template: str, others: Iterable[str]) -> tuple[str, ...]:
        """Those of the templates ``others`` that ``template`` waits for."""
        after = self.after.get(template)
        if after is None:
            return ()
        return tuple(n for n in others if n != template and self.covers(after, n))

    @staticmethod
    def covers(after: str, template: str) -> bool:
        """Whether ``after``, as a chain names it, is ``template`` or a series with it in."""
        if after == template:
            return True
        name = after.removesuffix(ANY_NUMBER)
        return (
            name != after
            and template.startswith(name)
            and template[len(name) :].isdigit()
        )

    def dependents(self, template: str) -> frozenset[str]:
        """The templates that wait for ``template``."""
        return frozenset(d for d in self.after if self.waits_for(d, (template,)))

    def gated(self) -> frozenset[str]:
        """Every template that waits for another."""
        return frozenset(self.after)

    def cycle(self) -> Optional[tuple[str, ...]]:
        """A loop of templates each waiting for the next, or None; it would never open."""
        paths: list[tuple[str, ...]] = [(name,) for name in sorted(self.after)]
        while paths:
            path = paths.pop(0)
            # Only a card that waits itself can carry a loop on.
            for name in self.waits_for(path[-1], sorted(self.after)):
                if name in path:
                    return path[path.index(name) :]
                paths.append((*path, name))
        return None
