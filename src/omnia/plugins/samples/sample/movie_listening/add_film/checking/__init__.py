"""The sound check: whether a clip has sound, and whether its lines are what is said in it. Pure.

- ``report``: :class:`SceneReport`, what was found about one scene, and :class:`Finding`.
- ``clip_sound``: :class:`ClipSound`, the finished clip's sound against its lines' times.
- ``doubts``: :class:`ModelDoubts`, a model's lines that look invented.
- ``comparison``: :class:`HeardComparison`, a subtitle's lines against what a model heard.
- ``timing``: :class:`SubtitleTiming`, a subtitle that runs early, late or at another speed.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.add_film.checking.clip_sound import (
    ClipSound,
)
from omnia.plugins.samples.sample.movie_listening.add_film.checking.comparison import (
    HeardComparison,
)
from omnia.plugins.samples.sample.movie_listening.add_film.checking.doubts import (
    ModelDoubts,
)
from omnia.plugins.samples.sample.movie_listening.add_film.checking.report import (
    Finding,
    SceneReport,
)
from omnia.plugins.samples.sample.movie_listening.add_film.checking.timing import (
    SubtitleTiming,
    TimeFit,
)

__all__ = [
    "ClipSound",
    "Finding",
    "HeardComparison",
    "ModelDoubts",
    "SceneReport",
    "SubtitleTiming",
    "TimeFit",
]
