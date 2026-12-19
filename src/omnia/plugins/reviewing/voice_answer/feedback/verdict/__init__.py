"""The verdict said out loud when the answer shows, for eyes-free review (TODO 42).

- ``judge``: :class:`VerdictJudge`, whether a spoken answer was right, wrong or missing.
- ``clips``: :class:`VerdictClips`, the bundled clips picked at random and the pause.
- ``announcer``: :class:`VerdictAnnouncer`, the clip and the pause put in front of the answer
  side's sounds (Anki's ``reviewer_will_play_answer_sounds``).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.plugins.reviewing.voice_answer.feedback.verdict.announcer import (
    VerdictAnnouncer,
)
from omnia.plugins.reviewing.voice_answer.feedback.verdict.clips import VerdictClips
from omnia.plugins.reviewing.voice_answer.feedback.verdict.judge import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    VERDICTS,
    VerdictJudge,
)

__all__ = [
    "CORRECT",
    "INCORRECT",
    "NO_ANSWER",
    "VERDICTS",
    "VerdictAnnouncer",
    "VerdictClips",
    "VerdictJudge",
]
