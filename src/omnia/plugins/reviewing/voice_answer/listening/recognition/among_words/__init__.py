"""The levels that hide the answer among other words (pure).

- ``neighbour_prompt``: :class:`SoundAlikeHint`, Sound-alikes: among words that sound like it.
- ``word_list_prompt``: :class:`WordListHint`, Word list: among everyday words unlike it, then
  the Acoustic check.
- ``items``: :class:`ItemsHint`, Word list on the back, over the note's items.
- ``guarded``: :class:`GuardedCheck`, what both of those share: silence is never an answer.
- ``spoken_proof``: :class:`SpokenProof`, whether anybody said what a prompted take wrote.
- ``distractors``: :class:`Distractors`, the everyday words Word list picks from.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.distractors import (
    Distractors,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.items import (
    ItemsHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.neighbour_prompt import (
    SoundAlikeHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.spoken_proof import (
    SpokenProof,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.word_list_prompt import (
    WordListHint,
)

__all__ = [
    "Distractors",
    "ItemsHint",
    "SoundAlikeHint",
    "SpokenProof",
    "WordListHint",
]
