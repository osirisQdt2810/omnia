"""Level 2's items: what a target field lists, each item's answer part, and its sound.

``item`` is what a round asks (:class:`Item`: its text, answer part and clip); ``rule`` how a
field is read (:class:`ExtractionRule`: Auto, Regex or Python); ``reader`` reads a note's items
by a target's rules (:class:`ItemReader`). ``items`` splits a field into items and
``answer_part`` picks each item's answer, each an interface with one subpackage per way (Auto,
Regex, Python); ``user_code`` keeps, compiles and checks the learner's own Python rules;
``sound`` finds an item's clip, else speaks it.

Pure but for ``sound.speech`` (Anki glue through ``anki_compat``).
"""

from omnia.plugins.reviewing.word_mastery.extraction.item import Item
from omnia.plugins.reviewing.word_mastery.extraction.reader import ItemReader
from omnia.plugins.reviewing.word_mastery.extraction.rule import (
    AUTO,
    MODES,
    PYTHON,
    REGEX,
    ExtractionRule,
)

__all__ = ["AUTO", "MODES", "PYTHON", "REGEX", "ExtractionRule", "Item", "ItemReader"]
