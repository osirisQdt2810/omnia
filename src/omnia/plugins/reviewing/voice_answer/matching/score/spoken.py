"""What a spoken answer brings to its score, and the score it earns (pure).

:class:`SpokenAnswer` is the input the score's factors read beyond the key-phrase report: the
whole transcript (fillers and pauses included), its language and stemming, how long the learner
took to start speaking, and the words' timings when the engine gave them. :class:`SpokenScore`
is the result: each factor's value, the score they make, and the breakdown Grading Status shows
("correct 100% × speed 0.92 × hesitation −5% = 87%").

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.intelligence.providers.stt.contract import TimedWord
from omnia.core.language.i18n import Text, tr

#: How each part of the breakdown is named (also the fold record's deduction labels).
CORRECT = Text("correct", "đúng")
SPEED = Text("speed", "tốc độ")
HESITATION = Text("hesitation", "ngập ngừng")


@dataclass(frozen=True)
class SpokenAnswer:
    """One spoken answer, as the score's factors read it.

    Attributes:
        transcript: Everything heard, fillers and ``…`` pauses included (``""``: not known,
            and then only the report is read).
        language: The answer's language (cleaning and the sound rule follow it).
        stem: Whether another form of a word counts (the card's "Reduce words to their stem").
        latency_s: Seconds from the moment it was ready to listen to the first sound, or None
            when not measured (Manual mode).
        words: The words with their timings, when the engine gave them (pauses are read from
            them, else from the transcript's ``…``).
    """

    transcript: str = ""
    language: str = ""
    stem: bool = True
    latency_s: Optional[float] = None
    words: tuple[TimedWord, ...] = ()


@dataclass(frozen=True)
class SpokenScore:
    """A spoken answer's score and how it was made.

    ``score = correctness × speed × (1 − hesitation) × (1 − self_correction) × (1 − helped)``.

    Attributes:
        correctness: The mean of the key phrases' scores, 0..1.
        speed: The speed factor, 0..1 (1.0: fast enough, or not measured).
        hesitation: What the hesitations beyond the allowance cost, 0..1.
        hesitations: How many were heard.
        self_correction: What the self-corrected phrase's share cost, 0..1.
        helped: The help declared for the card, 0..1.
        guess: The answer was a guess (a competing answer, too many tries): it scores 0.
    """

    correctness: float = 0.0
    speed: float = 1.0
    hesitation: float = 0.0
    hesitations: int = 0
    self_correction: float = 0.0
    helped: float = 0.0
    guess: bool = False

    @property
    def score(self) -> float:
        """The product of every factor, 0..1."""
        if self.guess:
            return 0.0
        kept = (
            self.speed
            * (1.0 - self.hesitation)
            * (1.0 - self.self_correction)
            * (1.0 - self.helped)
        )
        return max(0.0, min(1.0, self.correctness * kept))

    def deductions(self, self_correction: Any, help_label: Any) -> list[Any]:
        """``(label, 0..1)`` for every factor that cost something, in the formula's order
        (the fold record's deductions: speed as ``1 − speed``).

        Args:
            self_correction: The self-correction's label.
            help_label: The declared help's label.
        """
        listed = [
            (SPEED, 1.0 - self.speed),
            (HESITATION, self.hesitation),
            (self_correction, self.self_correction),
            (help_label, self.helped),
        ]
        return [(label, paid) for label, paid in listed if paid > 0]

    def breakdown(self, self_correction: Any, help_label: Any) -> str:
        """``"correct 100% × speed 0.92 × hesitation 1.00 × self-correction 1.00 = 92%"``;
        ``""`` for a guess.

        Every factor is listed, even a ``1.00`` one, so the whole formula is visible; help is
        shown only when it was declared (most cards never declare any).
        """
        if self.guess:
            return ""
        parts = [
            f"{tr(CORRECT)} {_percent(self.correctness)}",
            f"{tr(SPEED)} {self.speed:.2f}",
            f"{tr(HESITATION)} {1.0 - self.hesitation:.2f}",
            f"{tr(self_correction)} {1.0 - self.self_correction:.2f}",
        ]
        if self.helped > 0:
            parts.append(f"{tr(help_label)} {1.0 - self.helped:.2f}")
        return f"{' × '.join(parts)} = {_percent(self.score)}"


def _percent(value: float) -> str:
    """``0.875`` -> ``"88%"`` (whole percents: the breakdown is read at a glance)."""
    return f"{round(value * 100)}%"
