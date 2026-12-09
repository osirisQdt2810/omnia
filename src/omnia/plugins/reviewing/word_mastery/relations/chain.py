"""Which card of a note waits for which: the unlock chain of one note type (ADR-091).

Pure: no ``aqt``/``anki`` imports. Each card template may name the template it ``unlocks_after``;
its card in a note is locked until that note's card of the named template is secure. A template
that names none is always open. The chain is per note type and set in Memory Stages' settings,
where a cycle or a missing template blocks Save.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Optional

from omnia.plugins.reviewing.word_mastery.stages.template_spec import TemplateSpec


@dataclass(frozen=True)
class UnlockChain:
    """``dependent template -> its prerequisite template``, for one note type."""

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
        """The template ``template`` waits for; None: always open."""
        return self.after.get(template)

    def dependents(self, template: str) -> frozenset[str]:
        """The templates that wait for ``template``."""
        return frozenset(d for d, p in self.after.items() if p == template)

    def gated(self) -> frozenset[str]:
        """Every template that waits for another."""
        return frozenset(self.after)

    def cycle(self) -> Optional[tuple[str, ...]]:
        """A loop of templates each waiting for the next, or None; it would never open."""
        for start in sorted(self.after):
            seen: list[str] = []
            node: Optional[str] = start
            while node is not None and node not in seen:
                seen.append(node)
                node = self.after.get(node)
            if node is not None:
                return tuple(seen[seen.index(node) :])
        return None
