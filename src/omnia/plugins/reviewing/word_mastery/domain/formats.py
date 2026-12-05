"""How a card is asked: the format its memory calls for, and the formats its templates can show.

Pure: no ``aqt``/``anki`` imports.

* :class:`RecallFormat` — ``choice``, ``cued`` or ``produce``;
* :class:`FormatPolicy` — the format a card's current retrievability calls for;
* :class:`SupportedFormats` — the formats one note type's templates can draw, and the nearest of
  them to the one wanted.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Any

from omnia.plugins.reviewing.word_mastery.domain.memory import CardMemory


class RecallFormat(enum.Enum):
    """How a template should ASK, given how likely the learner is to recall right now.

    Asking for free recall of a word the learner has mostly lost produces a blank stare and a
    failed card; offering four choices for a word they know cold teaches nothing. The format
    follows retrievability so the question is hard enough to be worth answering, and no harder.
    """

    #: One-click multiple choice with immediate feedback.
    CHOICE = "choice"
    #: A hint (first letter, a cloze) — or, hands-free, prompt / pause / answer.
    CUED = "cued"
    #: Typed or free recall.
    PRODUCE = "produce"


@dataclass(frozen=True)
class FormatPolicy:
    """Picks the :class:`RecallFormat` from the shown card's current retrievability.

    ``R < cued_from`` → choice; ``cued_from <= R < produce_from`` → cued; above → produce. New,
    (re)learning and failed-this-session cards always get choice: there is nothing reliable to
    recall yet.
    """

    cued_from: float = 0.75
    produce_from: float = 0.90

    @classmethod
    def from_settings(cls, settings: Any) -> FormatPolicy:
        """Read the thresholds off the plugin's settings model."""
        return cls(cued_from=settings.cued_from, produce_from=settings.produce_from)

    def format_for(self, memory: CardMemory) -> RecallFormat:
        """The format for a card with ``memory``."""
        if memory.is_new or memory.unsettled:
            return RecallFormat.CHOICE
        retrievability = memory.recall.retrievability
        if retrievability >= self.produce_from:
            return RecallFormat.PRODUCE
        if retrievability >= self.cued_from:
            return RecallFormat.CUED
        return RecallFormat.CHOICE


#: The formats from easiest to hardest: the scale :class:`SupportedFormats` measures distance on.
_FORMAT_ORDER = (RecallFormat.CHOICE, RecallFormat.CUED, RecallFormat.PRODUCE)


@dataclass(frozen=True)
class SupportedFormats:
    """The question formats one note type's templates can actually draw.

    :class:`FormatPolicy` says what memory strength alone suggests; a template with no options
    list cannot ask in ``choice``, one with no hint cannot ask ``cued``. :meth:`fit` maps the
    wanted format to the nearest one the templates support — up the scale from ``choice``, down
    it from ``produce`` — so the template is never told a format it cannot show. On a tie (a
    ``cued`` card whose templates have only ``choice`` and ``produce``) the EASIER one wins: a
    question too easy costs one easy answer, one too hard costs a failed card and a lapse.

    Attributes:
        formats: The supported formats; never empty.
    """

    formats: frozenset[RecallFormat] = frozenset(_FORMAT_ORDER)

    @classmethod
    def of(cls, stored: Any) -> SupportedFormats:
        """Read the stored list leniently (ADR-010).

        Absent, not a list, or naming no format this version knows: every format. A value this
        version does not know (a newer Omnia's format) is ignored here and kept in storage.
        """
        if not isinstance(stored, list):
            return cls()
        known = {f for f in _FORMAT_ORDER if f.value in stored}
        return cls(frozenset(known)) if known else cls()

    def fit(self, wanted: RecallFormat) -> RecallFormat:
        """The supported format nearest to ``wanted``; the easier one on a tie."""
        rank = _FORMAT_ORDER.index
        return min(self.formats, key=lambda f: (abs(rank(f) - rank(wanted)), rank(f)))

    def values(self) -> list[str]:
        """The supported formats' names, easiest first."""
        return [f.value for f in _FORMAT_ORDER if f in self.formats]
