"""Picking an item's answer part: the interface and one subpackage per way.

``picker`` is the interface (:class:`AnswerPicker`, what a learner's own class subclasses);
``auto`` Omnia's own reading, ``regex`` a regular expression's first match, ``python`` the
learner's class.

Pure: no ``aqt``/``anki`` imports anywhere in this package.
"""

from omnia.plugins.reviewing.word_mastery.extraction.answer_part.auto import AutoPicker
from omnia.plugins.reviewing.word_mastery.extraction.answer_part.picker import (
    AnswerPicker,
)
from omnia.plugins.reviewing.word_mastery.extraction.answer_part.python import (
    PythonPicker,
)
from omnia.plugins.reviewing.word_mastery.extraction.answer_part.regex import (
    RegexPicker,
)

__all__ = ["AnswerPicker", "AutoPicker", "PythonPicker", "RegexPicker"]
