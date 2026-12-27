"""What one recording of a line says about how it was said (pure).

Everything comes from what a speech model and a sounds model heard in it and from the times of the
original's words; what neither tells is not shown.

- ``line``: :class:`SpokenLine`, the line as the card asks it.
- ``pace``: :class:`Pace`, the learner's time against the original's, and pauses it does not have.
- ``sounds``: :class:`Sounds`, the sounds of the words that were said.
- ``advice``: :class:`Advice`, the one thing to do better.
- ``result``: :class:`TakeResult`, all of it, for the page.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.advice import (
    Advice,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.line import (
    SpokenLine,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.pace import (
    Pace,
    Pause,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.result import (
    TakeResult,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.sounds import (
    Slip,
    Sounds,
)

__all__ = ["Advice", "Pace", "Pause", "Slip", "Sounds", "SpokenLine", "TakeResult"]
