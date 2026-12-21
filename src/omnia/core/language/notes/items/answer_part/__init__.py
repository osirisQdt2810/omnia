"""Picking an item's answer part: the interface and one subpackage per way.

``picker`` is the interface (:class:`AnswerPicker`, what a learner's own class subclasses);
``auto`` Omnia's own reading, ``regex`` a regular expression's first match, ``python`` the
learner's class.

Pure: no ``aqt``/``anki`` imports anywhere in this package.
"""

from omnia.core.language.notes.items.answer_part.auto import AutoPicker
from omnia.core.language.notes.items.answer_part.picker import (
    AnswerPicker,
)
from omnia.core.language.notes.items.answer_part.python import (
    PythonPicker,
)
from omnia.core.language.notes.items.answer_part.regex import (
    RegexPicker,
)

__all__ = ["AnswerPicker", "AutoPicker", "PythonPicker", "RegexPicker"]
