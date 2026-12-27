"""The key phrase of a line, and the name of a tape. Pure.

- ``phrase_rule``: :class:`PhraseRule`, what a key phrase must be, and one found by rule.
- ``writer``: :class:`PhraseWriter`, a text model that chooses them and names each tape.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.phrasing.phrase_rule import (
    PhraseRule,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.phrasing.writer import (
    Named,
    PhraseWriter,
    TextGenerator,
)

__all__ = ["Named", "PhraseRule", "PhraseWriter", "TextGenerator"]
