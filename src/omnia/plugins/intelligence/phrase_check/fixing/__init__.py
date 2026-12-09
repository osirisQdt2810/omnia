"""Phrase Check on note types: the rules, what a rule writes, and the Smart Notes tool.

* :mod:`.rules` — :class:`FixRule` (note type · source field → dest field, what is written,
  what happens to a dest that already holds something) and :class:`RuleBook`, the stored list
  read tolerantly and edited by merging;
* :mod:`.policy` — :class:`FixPolicy`, what one rule writes into one note, before and after the
  model is asked, and the corrected sentence with its changes marked;
* :mod:`.tally` — :class:`FixTally`, what a "Fix phrases…" run did, in one line;
* :mod:`.tool` — :class:`PhraseFixTool`, the "Phrase fix" tool offered to Smart Notes.

The Browser's "Fix phrases…" that runs the rules is :mod:`..batch`; this package decides, and
writes nothing.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.plugins.intelligence.phrase_check.fixing.policy import (
    MARK_CLASS,
    FieldFix,
    FixPolicy,
    marked_html,
)
from omnia.plugins.intelligence.phrase_check.fixing.rules import (
    WHEN_FILLED,
    WHEN_FILLED_LABELS,
    WHEN_OVERWRITE,
    WHEN_SKIP,
    WRITE_CORRECTED,
    WRITE_LABELS,
    WRITE_MARKED,
    WRITES,
    FixRule,
    RuleBook,
)
from omnia.plugins.intelligence.phrase_check.fixing.tally import FixTally
from omnia.plugins.intelligence.phrase_check.fixing.tool import (
    TOOL_NAME,
    TOOL_SERVICE,
    PhraseFixParams,
    PhraseFixTool,
)

__all__ = [
    "MARK_CLASS",
    "TOOL_NAME",
    "TOOL_SERVICE",
    "WHEN_FILLED",
    "WHEN_FILLED_LABELS",
    "WHEN_OVERWRITE",
    "WHEN_SKIP",
    "WRITES",
    "WRITE_CORRECTED",
    "WRITE_LABELS",
    "WRITE_MARKED",
    "FieldFix",
    "FixPolicy",
    "FixRule",
    "FixTally",
    "PhraseFixParams",
    "PhraseFixTool",
    "RuleBook",
    "marked_html",
]
