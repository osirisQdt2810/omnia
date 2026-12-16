"""Pure typing-accuracy logic (no Anki imports — unit-testable).

Anki marks a typed answer with ``.typeGood`` / ``.typeBad`` / ``.typeMissed`` spans; the
accuracy ratio is correct characters over total. The ratio maps to an ease by falling into one
of four bands — Again, Hard, Good, Easy, low to high (see :class:`GradingBands`); an empty /
no-markup answer has ratio 0. Each band's grade is fixed by where it sits; a band switched to
``"no"`` stages nothing, so the user's own press stands while the result is still logged.

The result code (good/bad/miss/empty) is what gets logged to the stats store; it is decided
from which markup spans are present, independent of the ease decision.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import t
from omnia.core.reviewer.ease_pipeline import EASE_NAMES, GraderStatus
from omnia.plugins.grading.answer_grading.stats.store import (
    RESULT_BAD,
    RESULT_EMPTY,
    RESULT_GOOD,
    RESULT_MISS,
)

EASE_AGAIN = 1
EASE_HARD = 2
EASE_GOOD = 3
EASE_EASY = 4

#: The stored toggle value that switches a band off: the band then stages nothing, and the
#: user's own key press stands. Every band shares it, which is what makes "No" one idea on the
#: settings track rather than four.
BAND_OFF = "no"


def accuracy_ratio(good: int, bad: int, missed: int) -> float:
    """Return correct/total character ratio in [0, 1] (0 when nothing was typed)."""
    total = good + bad + missed
    return good / total if total > 0 else 0.0


@dataclass(frozen=True)
class GradingBands:
    """Four bands of the accuracy ratio, each with a FIXED grade the user can switch off.

    Three cutoffs split ``[0, 1]``, low to high, and each cutoff belongs to the band above it::

        ratio < again_threshold          -> Again   (again_ease)
        ratio < threshold                -> Hard    (fail_ease)
        ratio < high_threshold           -> Good    (pass_ease)
        otherwise                        -> Easy    (high_ease)

    The grade of a band is where it sits, not a setting. When each band could be given any
    grade, one band could say what its neighbour said — a "fail" band graded Again next to an
    Again band, a "pass" band graded Easy under an Easy band — and the settings track stopped
    being a picture of the rule. What is left to choose is whether a band acts at all:
    :data:`BAND_OFF` stages nothing, so the user's own press stands.

    The cutoffs are SYNCED, so an inconsistent set can arrive from another device or another
    release. Each is read so that it still grades sensibly rather than being refused:

    * ``again_threshold`` 0 means no Again band; above ``threshold`` it reads as ``threshold``
      (every fail is then Again).
    * ``high_threshold`` 0, or below ``threshold``, means no Easy band. EQUAL to ``threshold``
      means the Good band has no width: every pass is Easy. 1.0 means only a perfect answer is.

    Attributes:
        threshold: The pass mark.
        again_threshold: Below this, Again.
        high_threshold: At or above this, Easy (see :attr:`easy_open`).
        again_ease / fail_ease / pass_ease / high_ease: Each band's toggle: its grade's own
            name, or :data:`BAND_OFF`.
    """

    threshold: float = 0.7
    again_threshold: float = 0.0
    high_threshold: float = 0.0
    again_ease: str = "again"
    fail_ease: str = "hard"
    pass_ease: str = "good"
    high_ease: str = "easy"

    @classmethod
    def from_settings(cls, settings: Any) -> GradingBands:
        """Read the bands off a settings object, defaulting whatever it does not carry.

        ``getattr`` rather than attribute access: a settings object stored by a build without
        one of these fields is loaded as it is (``PersistedModel`` is ``extra="allow"``), and a
        grader that raised on the first review after an upgrade would be a worse bug than a
        default. A cutoff stored as ``None`` reads as 0, i.e. that band is closed.

        ``settings`` is typed ``Any`` because it is read by attribute name only: a
        ``AnswerGradingSettings``, or one of an older shape missing some of these attributes.
        The fallbacks are the settings model's own defaults, so there is one copy of them.
        """
        # Imported here, not at module level: config imports this module (for BAND_OFF).
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        fields = AnswerGradingSettings.__fields__

        def stored(name: str) -> Any:
            return getattr(settings, name, fields[name].default)

        def cutoff(name: str) -> float:
            return float(stored(name) or 0.0)

        def toggle(name: str) -> str:
            return str(stored(name))

        return cls(
            threshold=cutoff("threshold"),
            again_threshold=cutoff("again_threshold"),
            high_threshold=cutoff("high_threshold"),
            again_ease=toggle("again_ease"),
            fail_ease=toggle("fail_ease"),
            pass_ease=toggle("pass_ease"),
            high_ease=toggle("high_ease"),
        )

    @property
    def easy_open(self) -> bool:
        """Whether there is an Easy band at all.

        Zero is how "no Easy band" is stored, and a cutoff below the pass mark would put Easy
        under Good — read as closed, which is what every older build did with both.
        """
        return self.high_threshold > 0 and self.high_threshold >= self.threshold

    def ease_for(self, ratio: float) -> Optional[int]:
        """The ease to stage for ``ratio`` (accuracy in [0, 1]), or ``None`` to stage nothing.

        A toggle value that is neither the band's grade nor :data:`BAND_OFF` — a hand-edited
        config, or one from a newer build — grades with the band's own ease rather than staging
        nothing: a grader that quietly stops grading is harder to notice than one that grades
        plainly.
        """
        reaches = GraderStatus.reaches
        if not reaches(ratio, min(self.again_threshold, self.threshold)):
            return self._stage(self.again_ease, EASE_AGAIN)
        if not reaches(ratio, self.threshold):
            return self._stage(self.fail_ease, EASE_HARD)
        if self.easy_open and reaches(ratio, self.high_threshold):
            return self._stage(self.high_ease, EASE_EASY)
        return self._stage(self.pass_ease, EASE_GOOD)

    def bands(self) -> str:
        """The bands, in words, for Grading Status' tip (an open Easy band included)."""
        steps = [
            (min(self.again_threshold, self.threshold), EASE_NAMES[EASE_HARD]),
            (self.threshold, EASE_NAMES[EASE_GOOD]),
        ]
        if self.easy_open:
            steps.append((self.high_threshold, EASE_NAMES[EASE_EASY]))
        return GraderStatus.band_words(EASE_NAMES[EASE_AGAIN], steps)

    @staticmethod
    def _stage(toggle: str, ease: int) -> Optional[int]:
        return None if toggle == BAND_OFF else ease

    def status(
        self,
        plugin_id: str,
        name: str,
        *,
        has_typing_box: bool,
        ratio: Optional[float],
    ) -> GraderStatus:
        """What these bands will do (or did) to one card, for the learner to read.

        Args:
            has_typing_box: Whether the card's front asks to type the answer; without one
                nothing is measured and the grader never acts.
            ratio: The accuracy measured for the card on screen, or None before the answer.
        """

        def said(state: str, reason: str, applies: bool = True) -> GraderStatus:
            label = t("Typing", "Gõ")
            return GraderStatus(
                plugin_id, name, label, state, reason, applies, bands=self.bands()
            )

        if not has_typing_box:
            return said(
                t("will not apply", "không áp dụng"),
                t("This card has no typing box.", "Thẻ này không có ô gõ đáp án."),
                False,
            )
        if ratio is None:
            return said(
                t("on", "đang bật"),
                t(
                    "Your typed answer will set the grade (pass mark {mark}).",
                    "Câu trả lời bạn gõ sẽ quyết định điểm (mốc đạt {mark}).",
                    mark=f"{self.threshold:.0%}",
                ),
            )
        ease = self.ease_for(ratio)
        typed = f"{ratio:.0%}"
        if ease is None:
            return said(
                t("band off", "dải đang tắt"),
                t(
                    "{typed} typed correctly falls in a band switched to No: "
                    "your own press stands.",
                    "Gõ đúng {typed}, rơi vào dải đã chuyển sang Không: "
                    "nút bạn nhấn được giữ nguyên.",
                    typed=typed,
                ),
                False,
            )
        return said(
            t("measured: {grade}", "đã đo: {grade}", grade=EASE_NAMES[ease]),
            t(
                "{typed} typed correctly; this replaces the button you press.",
                "Gõ đúng {typed}; điểm này thay cho nút bạn nhấn.",
                typed=typed,
            ),
        )


def result_code(has_good: bool, has_bad: bool, has_miss: bool) -> int:
    """Map the presence of typed-answer markup spans to a result code.

    Mirrors the reference's precedence (miss > bad > good); when no span is present the
    answer is treated as empty.
    """
    if has_miss:
        return RESULT_MISS
    if has_bad:
        return RESULT_BAD
    if has_good:
        return RESULT_GOOD
    return RESULT_EMPTY
