"""Each stretch of the answer aligned with the transcript yet heard otherwise, put in place
(``misheard``: :class:`AlignedStretchSource`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.aligned_stretch.misheard import (
    MAX_STRETCH,
    AlignedStretchSource,
)

__all__ = ["MAX_STRETCH", "AlignedStretchSource"]
