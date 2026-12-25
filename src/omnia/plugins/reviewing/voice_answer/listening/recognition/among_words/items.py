"""Word list on the back: the words listened for are the list (:class:`ItemsHint`, pure).

The back already sends the word that moves on and the note's items as one list ("done, brave,
courageous."), so nothing is mixed in. What Word list adds is the check that somebody spoke
(:class:`~.spoken_proof.SpokenProof`), so silence never says an item; the Acoustic check then
runs on the one item the take fits best
(:class:`~omnia.plugins.reviewing.voice_answer.listening.moving_on.item_match.ItemMatch`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.provider import STTProvider
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.guarded import (
    GuardedCheck,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    Hearing,
    HintPrompt,
    answer_prompt,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import (
    LABELS,
    WORD_LIST,
)


class ItemsHint(GuardedCheck):
    """The speech model is told the words that move the card on, and silence says none."""

    strength = WORD_LIST
    label = LABELS[WORD_LIST]

    def prompt(self) -> HintPrompt:
        return HintPrompt(answer_prompt(self.card.answers))

    def checked(
        self, hearing: Hearing, stt: STTProvider, audio: bytes, language: str
    ) -> Hearing:
        return hearing
