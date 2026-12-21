"""Splitting a target field into its items: the interface and one subpackage per way.

``splitter`` is the interface (:class:`ItemSplitter`, what a learner's own class subclasses);
``auto`` Omnia's own reading, ``regex`` a regular expression's matches, ``python`` the learner's
class.

Pure: no ``aqt``/``anki`` imports anywhere in this package.
"""

from omnia.core.language.notes.items.splitting.auto import AutoSplitter
from omnia.core.language.notes.items.splitting.python import (
    PythonSplitter,
)
from omnia.core.language.notes.items.splitting.regex import RegexSplitter
from omnia.core.language.notes.items.splitting.splitter import (
    ItemSplitter,
)

__all__ = ["AutoSplitter", "ItemSplitter", "PythonSplitter", "RegexSplitter"]
