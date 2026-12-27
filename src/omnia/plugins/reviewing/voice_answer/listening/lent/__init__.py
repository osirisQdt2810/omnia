"""Voice Answer's listening lent to a feature that asks a card's question itself (ADR-124).

- ``steps``: :class:`StepListening`, the card's own listeners run step by step on a card asked
  in steps.

- ``provider``: :class:`LentAnswers`, the core ``SpokenAnswers`` seam's provider, published
  while Voice Answer is on.
- ``turn``: :class:`LentTurn`, one asked answer: prompt, listen, hear, score, verdict.
- ``rule``: :class:`CardRule`, whether what another feature heard is the answer.
- ``playback``: :class:`ClipQueue`, clips said one after another through Anki's player.

No ``aqt`` import.
"""

from omnia.plugins.reviewing.voice_answer.listening.lent.playback import ClipQueue
from omnia.plugins.reviewing.voice_answer.listening.lent.provider import LentAnswers
from omnia.plugins.reviewing.voice_answer.listening.lent.rule import CardRule
from omnia.plugins.reviewing.voice_answer.listening.lent.steps import StepListening
from omnia.plugins.reviewing.voice_answer.listening.lent.turn import LentTurn

__all__ = ["CardRule", "ClipQueue", "LentAnswers", "LentTurn", "StepListening"]
