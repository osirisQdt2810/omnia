"""Where each line stands in its sound, and whether the sound says what is written. Pure.

- ``pauses``: :class:`PauseCutter`, a sound of letters and sentences cut where nobody speaks.
- ``script_check``: :class:`ScriptCheck`, the script held against what a speech model heard.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.cutting.pauses import (
    PauseCutter,
    Stretch,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.cutting.script_check import (
    ScriptCheck,
)

__all__ = ["PauseCutter", "ScriptCheck", "Stretch"]
