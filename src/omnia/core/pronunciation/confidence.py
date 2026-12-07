"""How sure the model was of a word, in three bands a page can show (pure).

Whisper gives each word a probability. A clearly spoken word usually scores above 0.9; a word
the model hesitated over lands between one half and four fifths; below one half it was close to
a guess. The bands are display only: probabilities are not comparable across engines, and none
of this reaches a grade.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.language.i18n import Text

SURE = "sure"
UNSURE = "unsure"
DOUBTFUL = "doubtful"
#: The engine reported no probability (every cloud API).
UNKNOWN = "unknown"

_LABELS = {
    SURE: Text("sure", "chắc chắn"),
    UNSURE: Text("unsure (dotted line)", "chưa chắc (gạch chấm)"),
    DOUBTFUL: Text("doubtful (wavy line, ?)", "đáng ngờ (gạch lượn sóng, ?)"),
    UNKNOWN: Text("not reported", "không có số liệu"),
}


class ConfidenceBands:
    """Sorts a word's probability into :data:`SURE`, :data:`UNSURE` or :data:`DOUBTFUL`.

    Args:
        sure_from: A probability at or above this is sure.
        unsure_from: At or above this (and below ``sure_from``) is unsure; below is doubtful.
    """

    def __init__(self, sure_from: float = 0.8, unsure_from: float = 0.5) -> None:
        self._sure_from = sure_from
        self._unsure_from = unsure_from

    def band(self, probability: Optional[float]) -> str:
        """The band of ``probability`` (:data:`UNKNOWN` for None)."""
        if probability is None:
            return UNKNOWN
        if probability >= self._sure_from:
            return SURE
        return UNSURE if probability >= self._unsure_from else DOUBTFUL

    @staticmethod
    def label(band: str) -> Text:
        """What the legend calls ``band``, its marking included (never colour alone)."""
        return _LABELS.get(band, _LABELS[UNKNOWN])

    @staticmethod
    def bands() -> tuple[str, ...]:
        """The bands a legend lists, surest first."""
        return (SURE, UNSURE, DOUBTFUL)
