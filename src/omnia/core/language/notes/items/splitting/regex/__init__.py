"""Items read with the learner's regular expression: every match, or its first group.

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.core.language.notes.items.splitting.regex.pattern import (
    RegexSplitter,
)

__all__ = ["RegexSplitter"]
