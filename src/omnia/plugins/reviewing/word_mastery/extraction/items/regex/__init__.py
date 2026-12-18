"""Items read with the learner's regular expression: every match, or its first group.

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.plugins.reviewing.word_mastery.extraction.items.regex.pattern import (
    RegexSplitter,
)

__all__ = ["RegexSplitter"]
