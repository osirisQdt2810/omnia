"""Items read by the learner's own Python class (kept on this computer only).

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.core.language.notes.items.splitting.python.custom import (
    PythonSplitter,
)

__all__ = ["PythonSplitter"]
