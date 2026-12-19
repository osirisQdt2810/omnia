"""``ScoreSheet``: what one ``POST /v1/audio/score`` answered, beyond the numbers (pure).

A Whisper Scoring model answers each candidate's mean log-probability per token. A sounds model
(omnia-infer 1.4, D49: ``wav2vec2-phonemes-large``) answers the same number per phoneme, the
phonemes it scored each candidate as, and the phonemes it heard in the take, all in its own
alphabet (``espeak-ipa``), so the take's sounds can be compared with an answer's without a G2P
of Omnia's own.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScoreSheet:
    """One clip's scores.

    Attributes:
        scores: Each candidate's mean log-probability (per token, or per phoneme), in the
            order sent (higher: likelier).
        phonemes: A sounds model's: each candidate's phonemes as scored (``()`` for one it
            could not read, a word its G2P does not know); empty from a Whisper model.
        heard: A sounds model's: the phonemes it heard in the take, in order.
        inventory: A sounds model's alphabet (``"espeak-ipa"``); ``""`` from a Whisper model.
    """

    scores: tuple[float, ...]
    phonemes: tuple[tuple[str, ...], ...] = ()
    heard: tuple[str, ...] = ()
    inventory: str = ""

    @property
    def by_sounds(self) -> bool:
        """Whether a sounds model scored it (it says what it heard, and in which alphabet)."""
        return bool(self.inventory)
