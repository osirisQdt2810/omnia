"""A field's items: what a field lists, each item's answer part, and its clip.

A field that lists several answers (``bounce back (phr. v): to recover quickly<br>rally``) is
read into items by rules a learner picks: Omnia's own reading (Auto), a regular expression, or a
Python class of their own. Memory Stages' Level 2 asks them one by one; any feature that needs
a field's items reads them here, so two features never read one field two ways.

Modules:

- ``rule``: how a field is read (:class:`ExtractionRule`: Auto, Regex or Python).
- ``reader``: a note's items by a field's rules (:class:`ItemReader`), each an :class:`Item`
  (its text, answer part and clip).
- ``source``: one field whose items count, with its rules (:class:`ItemSource`), as a setting
  that lists several fields stores it.
- ``clip_matcher``: which audio file of a Sound field is an item's (:class:`ClipMatcher`).
- ``splitting``: splitting a field into items, an interface with one subpackage per way.
- ``answer_part``: picking each item's answer, an interface with one subpackage per way.
- ``custom_rules``: keeps, compiles and checks the learner's own Python rules.

Pure: no ``aqt``/``anki`` imports anywhere in this package.
"""

from omnia.core.language.notes.items.clip_matcher import ClipMatcher
from omnia.core.language.notes.items.reader import Item, ItemReader
from omnia.core.language.notes.items.rule import (
    AUTO,
    MODES,
    PYTHON,
    REGEX,
    ExtractionRule,
)
from omnia.core.language.notes.items.source import ItemSource

__all__ = [
    "AUTO",
    "MODES",
    "PYTHON",
    "REGEX",
    "ClipMatcher",
    "ExtractionRule",
    "Item",
    "ItemReader",
    "ItemSource",
]
