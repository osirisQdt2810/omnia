"""Which rows of a note type can be worked out again for free (:class:`DerivedRows`).

Pure: no ``aqt``/``anki`` import.

A **derived row** is one whose whole tool chain is deterministic and provider-free — a picker,
a filename extractor — AND that declares it follows its sources (a ``recompute`` edge): its value
is a function of the note's other fields, and making it again costs nothing. The declaration is
what keeps a row the learner shapes by hand out of it: a cloze or a formatted meaning is
deterministic too, but without the edge nobody has said that what it holds may be replaced by
what its tool would make. A **follower** is a row with a ``recompute`` edge onto a derived
row (or onto another follower) that can be remade without an LLM: a sound row with its own
provider and a named voice. Auto-detect voices are left out on purpose, because detecting the
language asks the LLM.

The rows chosen here are what "bring the existing notes up to date" runs after a sample update:
the derived rows with their overwrite switch on, the followers as configured (so they only run
when what they follow changed).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from omnia.core.intelligence.providers.presets import AUTO_VOICES
from omnia.plugins.intelligence.smart_notes.engine import compile_note_type_rules
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import get_tool

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesFieldRule,
        SmartNotesNoteTypeConfig,
    )


class DerivedRows:
    """The derived rows of one note type and the free rows that follow them.

    Args:
        config: The note type's Smart Notes config.
    """

    def __init__(self, config: SmartNotesNoteTypeConfig) -> None:
        self._config = config
        rules = compile_note_type_rules(config)
        self.derived: frozenset[str] = frozenset(
            _key(rule.target_field)
            for rule in rules
            if _is_free_derivation(rule)
            and any(dep.recompute for dep in rule.depends_on)
        )
        self.followers: frozenset[str] = _followers(rules, self.derived)

    def __bool__(self) -> bool:
        """True when the note type has at least one derived row."""
        return bool(self.derived)

    def run_config(self) -> Optional[SmartNotesNoteTypeConfig]:
        """The config a refresh runs: only the chosen rows, the derived ones set to overwrite.

        ``None`` when the note type has no derived row, so there is nothing to refresh.
        """
        if not self.derived:
            return None
        chosen = self.derived | self.followers
        fields = [
            (
                row.copy(update={"overwrite": True})
                if _key(row.field) in self.derived
                else row
            )
            for row in self._config.fields
            if _key(row.field) in chosen
        ]
        narrowed: SmartNotesNoteTypeConfig = self._config.copy(
            update={"fields": fields}
        )
        return narrowed


def _is_free_derivation(rule: SmartNotesFieldRule) -> bool:
    """Whether every tool of ``rule``'s chain is known here, deterministic and provider-free.

    An unknown tool (a user tool this computer does not have) answers no: what it would do
    cannot be known, so it is never run on the learner's behalf.
    """
    if not rule.tools:
        return False
    for spec in rule.tools:
        cls = get_tool(spec.name)
        if cls is None or not cls.deterministic or cls.uses_provider:
            return False
    return True


def _may_follow(rule: SmartNotesFieldRule) -> bool:
    """Whether ``rule`` can be remade with no LLM: a sound row with its own provider and voice."""
    return (
        rule.kind == "tts"
        and bool(rule.provider)
        and bool(rule.voice)
        and rule.voice != AUTO_VOICES
    )


def _followers(
    rules: list[SmartNotesFieldRule], derived: frozenset[str]
) -> frozenset[str]:
    """The rows reachable from ``derived`` through ``recompute`` edges that may follow freely.

    A free derived row reached this way is already in ``derived``; a row that would need an
    LLM stops the walk there, and what follows IT is not reached either.
    """
    chosen = set(derived)
    followers: set[str] = set()
    grew = True
    while grew:
        grew = False
        for rule in rules:
            target = _key(rule.target_field)
            if target in chosen or not _may_follow(rule):
                continue
            if any(
                dep.recompute and _key(dep.field) in chosen for dep in rule.depends_on
            ):
                chosen.add(target)
                followers.add(target)
                grew = True
    return frozenset(followers)


def _key(name: str) -> str:
    """A field name as compared everywhere: Anki's names are case-insensitive."""
    return name.strip().lower()
