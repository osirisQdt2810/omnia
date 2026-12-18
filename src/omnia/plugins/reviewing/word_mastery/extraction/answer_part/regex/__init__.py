"""An item's answer part read with the learner's regular expression: its first match.

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.plugins.reviewing.word_mastery.extraction.answer_part.regex.pattern import (
    RegexPicker,
)

__all__ = ["RegexPicker"]
