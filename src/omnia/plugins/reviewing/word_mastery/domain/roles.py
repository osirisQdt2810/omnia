"""What each of a note type's card templates is for: core, truth or relation.

Pure: no ``aqt``/``anki`` imports. The relation templates are the ones
:class:`~omnia.plugins.reviewing.word_mastery.domain.relations.relation_gate.RelationGate` locks until the word is secure.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from typing import Optional


@dataclass(frozen=True)
class NoteTypeRoles:
    """What each of a note type's card templates is for.

    ``None`` and an empty set mean different things for the two optional roles: ``None`` is
    "not configured, use the default", an empty set is "configured: none". The settings dialog
    always writes explicit lists, so a user who sets every template to "Not used" gets exactly
    that, not the default back.

    Attributes:
        core_templates: Templates whose cards measure the word itself (definition, example
            cloze). None: every template that is not a relation template.
        relation_templates: Synonym / antonym / family / phrasal cards, gated by
            :class:`~.relations.RelationGate`. A template named here is never core or truth.
        truth_templates: The templates where recall is actually measured (the typed card);
            the word's strength is read from them once one is reviewed. None: filled in by
            :meth:`with_default_truth` (the typed templates). Empty: the weakest core card
            speaks for the word.
    """

    core_templates: Optional[frozenset[str]] = None
    relation_templates: frozenset[str] = frozenset()
    truth_templates: Optional[frozenset[str]] = None

    @classmethod
    def of(
        cls,
        core: Optional[Sequence[str]] = None,
        relation: Sequence[str] = (),
        truth: Optional[Sequence[str]] = None,
    ) -> NoteTypeRoles:
        """Build from name lists (None for "not configured")."""
        return cls(
            None if core is None else frozenset(core),
            frozenset(relation),
            None if truth is None else frozenset(truth),
        )

    def with_default_truth(self, templates: Iterable[str]) -> NoteTypeRoles:
        """These roles, with ``templates`` as the truth templates if none were configured."""
        if self.truth_templates is not None:
            return self
        return replace(
            self,
            truth_templates=frozenset(t for t in templates if not self.is_relation(t)),
        )

    def named(self) -> frozenset[str]:
        """Every template name any role lists."""
        return (
            (self.core_templates or frozenset())
            | self.relation_templates
            | (self.truth_templates or frozenset())
        )

    def is_relation(self, template: str) -> bool:
        """``template`` is gated."""
        return template in self.relation_templates

    def is_truth(self, template: str) -> bool:
        """``template`` measures recall for real."""
        return (
            self.truth_templates is not None
            and template in self.truth_templates
            and not self.is_relation(template)
        )

    def is_core(self, template: str) -> bool:
        """``template`` measures the word."""
        if self.is_relation(template):
            return False
        return self.core_templates is None or template in self.core_templates
