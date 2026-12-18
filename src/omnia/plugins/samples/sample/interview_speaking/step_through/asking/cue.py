"""A part's cue: how each of its sentences starts (:class:`PartCue`).

A cue in between "pick it" and "say it all" hints a part without giving it away: the first
words of each of its sentences, so the learner hears where each point goes ("Without it, … ·
The catch is … · That's why, …"). A sentence of :data:`OPENING_WORDS` words or fewer shows its
first word only.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.step_through.answer.parts import (
    sentences,
)

#: How many words of each sentence the cue shows.
OPENING_WORDS = 3
#: What stands for the rest of a sentence.
REST = "…"


class PartCue:
    """Builds the cue of one part."""

    @staticmethod
    def of(text: str) -> str:
        """``text``'s cue: each sentence's opening words, then ``…``, joined by `` · ``."""
        cues = []
        for sentence in sentences(text):
            words = sentence.split()
            shown = OPENING_WORDS if len(words) > OPENING_WORDS else 1
            cues.append(" ".join(words[:shown]) + f" {REST}")
        return " · ".join(cues)
