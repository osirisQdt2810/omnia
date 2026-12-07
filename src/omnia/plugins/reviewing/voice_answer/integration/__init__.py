"""Voice Answer's Anki glue: the reviewer operations, over :mod:`omnia.core.system.anki_compat`.

* :mod:`.reviewer` — :class:`ReviewerBridge`, the one object the controller asks about the
  card on screen and the reviewer webview, so its whole flow runs headless against a fake.
* :mod:`.audio_gate` — :class:`QuestionAudioGate`, when the question's own audio has finished,
  from the signals Auto Flip waits on, so hands-free listening never records the card.
* :mod:`.shortcuts` — :class:`ReviewerKeys`, the record and Pronunciation check keys added to
  the reviewer's, each unless something already holds it.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.integration.audio_gate import (
    QuestionAudioGate,
)
from omnia.plugins.reviewing.voice_answer.integration.reviewer import ReviewerBridge
from omnia.plugins.reviewing.voice_answer.integration.shortcuts import (
    ReviewerKey,
    ReviewerKeys,
)

__all__ = ["QuestionAudioGate", "ReviewerBridge", "ReviewerKey", "ReviewerKeys"]
