"""Items read by the learner's own Python class (kept on this computer only).

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.plugins.reviewing.word_mastery.extraction.items.python.custom import (
    PythonSplitter,
)

__all__ = ["PythonSplitter"]
