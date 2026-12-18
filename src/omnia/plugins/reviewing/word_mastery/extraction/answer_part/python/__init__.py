"""An item's answer part picked by the learner's own Python class (on this computer only).

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.plugins.reviewing.word_mastery.extraction.answer_part.python.custom import (
    PythonPicker,
)

__all__ = ["PythonPicker"]
