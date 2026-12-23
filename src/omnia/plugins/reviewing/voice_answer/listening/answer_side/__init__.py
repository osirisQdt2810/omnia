"""What the answer side does by voice: moving on by itself when the spoken answer was right,
saying the answer again when it was wrong, or saying "done" (ADR-106, TODO 48). Never a grade.

The settings, each card's plan and what a listen on the back waits to hear, all pure; the
listener that acts on them is :mod:`..moving_on`.

Modules:

- ``again``: the answer said again after a wrong one (:class:`~.again.SayAgain`, a cue).
- ``cue``: what a listen on the back waits to hear (:class:`~.cue.Cue`) and what one take
  comes to (:class:`~.cue.Outcome`), pure.
- ``fields``: the settings: ``done_*`` (the Mode row's "On the answer" view), and moving on
  after the verdict (After answering), declared once (pure).
- ``overlap``: why listening while the card's audio plays cannot act on this computer now
  (:class:`~.overlap.OverlapLine`, pure).
- ``plan``: what one card's back does after the first answer's verdict
  (:class:`~.plan.BackPlan`, pure).
- ``setup``: how one card listens for "done", from the settings it reads
  (:class:`~.setup.DoneSetup`, the "done" cue, pure).
- ``word``: whether a take said "done" (:class:`~.word.DoneWord`, pure).

The settings model imports ``fields``, so the modules that read the settings model or the
verdict (the plan, the cue saying it again) are imported from their modules, never re-exported
here.
"""

from omnia.plugins.reviewing.voice_answer.listening.answer_side.cue import Cue, Outcome
from omnia.plugins.reviewing.voice_answer.listening.answer_side.setup import DoneSetup
from omnia.plugins.reviewing.voice_answer.listening.answer_side.word import DoneWord

__all__ = ["Cue", "DoneSetup", "DoneWord", "Outcome"]
