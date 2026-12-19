"""What Overdue Guard does to one example card, step by step: its settings page's grade path.

The preview on Overdue Guard's page walks an example card — an interval, how late it is, the
button pressed, and where the answer came from (a press, or a typed, spoken or chosen answer
that was measured) — through the rule as the reviewer applies it: the measured grade, the
lowering to Hard, Force Again, the cap on Hard's wait, then what Anki receives. It is the real :class:`OverdueRule` and :class:`HardCap`, so the page can never
say something the reviewer would not do.

The one thing the rule does not know is the interval each grade gives: that is Anki's
scheduler, which a settings page has no card for. :class:`ExampleCard` estimates it with Anki's
default SM-2 factors, and the page says "about" wherever one is shown.

Pure: no ``aqt``/``anki`` imports, so it unit-tests headless.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import Help, t
from omnia.core.reviewer.ease_pipeline import EASE_NAMES, GradeSource
from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings
from omnia.plugins.grading.overdue_guard.detection.rule import (
    EASE_AGAIN,
    EASE_HARD,
    OverdueRule,
    day_count,
)
from omnia.plugins.grading.overdue_guard.scheduling.hard_cap import HardCap

#: Anki's default SM-2 factors (deck options: Hard interval, starting ease, Easy bonus). Only
#: for the estimate the preview labels as one; FSRS schedules differently.
_HARD_FACTOR = 1.2
_EASE_FACTOR = 2.5
_EASY_BONUS = 1.3

_EASE_EASY = 4


@dataclass(frozen=True)
class ExampleCard:
    """The example the preview offers: an interval, how late it is, the grade and its source.

    Attributes:
        interval: The card's interval, in days (at least 1).
        late: Days past its due date (0 = on time).
        pressed: The ease pressed, 1-4 — or, when ``source`` is set, the grade measured.
        source: What the grade was measured off (typed, spoken, a choice); None for a
            button press.
    """

    interval: float = 10.0
    late: float = 9.0
    pressed: int = 3
    source: Optional[GradeSource] = None

    @classmethod
    def of(cls, example: Mapping[str, Any]) -> ExampleCard:
        """The example the page sent; a missing or unreadable value keeps its default.

        ``source`` is a measured source's value (``"typed"``); anything else is "a press".
        """
        default = cls()
        named = str(example.get("source", ""))
        measured = {s.value: s for s in GradeSource if s is not GradeSource.BUTTON}
        return cls(
            interval=max(1.0, _number(example.get("interval"), default.interval)),
            late=max(0.0, _number(example.get("late"), default.late)),
            pressed=min(
                _EASE_EASY, max(EASE_AGAIN, int(_number(example.get("pressed"), 3)))
            ),
            source=measured.get(named),
        )

    def hard_days(self) -> float:
        """The interval a Hard press gives, estimated: at least a day more than now."""
        return max(self.interval * _HARD_FACTOR, self.interval + 1)

    def days_after(self, ease: int) -> float:
        """The interval ``ease`` gives, estimated; 0 for Again (back to relearning)."""
        if ease == EASE_AGAIN:
            return 0.0
        if ease == EASE_HARD:
            return self.hard_days()
        if ease == _EASE_EASY:
            return (self.interval + self.late) * _EASE_FACTOR * _EASY_BONUS
        return (self.interval + self.late / 2) * _EASE_FACTOR


class GradePath:
    """The example card through Overdue Guard: each step, and what Anki receives.

    Args:
        settings: The settings on screen (unsaved).
        card: The example.
    """

    def __init__(self, settings: OverdueGuardSettings, card: ExampleCard) -> None:
        self._settings = settings
        self._card = card
        self._rule = OverdueRule(
            ratio=settings.ratio,
            min_days=settings.min_days,
            force_again_after_days=settings.force_again_after_days,
            trusted=settings.trusted_sources(),
        )
        self._cap = HardCap(settings.hard_cap_factor, settings.hard_cap_days)

    def payload(self) -> dict[str, Any]:
        """The path as the page draws it, in the interface language.

        Each step is ``{"applies", "ease", "name", "note"}``: whether it acts on this card, the
        grade after it, and one line saying why. ``outcome`` says what the final grade means
        for the card.
        """
        card = self._card
        forced = self._rule.forced_ease(
            card.pressed, card.interval, card.late, card.hard_days(), card.source
        )
        final = card.pressed if forced is None else forced
        lowered = forced is not None
        cap_ease = EASE_HARD if lowered else card.pressed
        escalated = forced == EASE_AGAIN
        capped = self._capped(final)
        return {
            "pressed": _grade(card.pressed),
            "measure": {
                **_grade(card.pressed),
                "applies": card.source is not None,
                "note": self._measure_note(),
            },
            "cap": {**_grade(cap_ease), "applies": lowered, "note": self._cap_note()},
            "escalate": {
                **_grade(final if escalated else cap_ease),
                "applies": escalated,
                "note": self._escalate_note(lowered, escalated, final),
            },
            "hard_cap": {
                **_grade(final),
                "applies": capped is not None,
                "note": self._hard_cap_note(final, capped),
            },
            "final": _grade(final),
            "outcome": self._outcome(final, capped),
            "estimate": self._estimate_help(),
        }

    def _overdue(self) -> bool:
        return self._rule.is_overdue(self._card.interval, self._card.late)

    def _capped(self, final: int) -> Optional[int]:
        """What the cap leaves of Hard's estimated wait, when the card ends at a late Hard."""
        if final != EASE_HARD or not self._overdue():
            return None
        return self._cap.shortened(self._card.interval, self._card.hard_days())

    def _measure_note(self) -> str:
        source = self._card.source
        if source is None:
            return t(
                "Nothing measured this answer: your press is the grade.",
                "Lượt trả lời này không được đo: nút bạn nhấn là điểm.",
            )
        return t(
            "The grade was measured off {source}.",
            "Điểm được đo từ {source}.",
            source=source.label,
        )

    def _cap_note(self) -> str:
        card = self._card
        if card.pressed == EASE_AGAIN:
            return t("Again is never changed.", "Again không bao giờ bị đổi.")
        share = f"{card.late / card.interval:.1f}"
        needed = day_count(self._rule.overdue_from(card.interval))
        late = day_count(card.late)
        if not self._overdue():
            return t(
                "{late} late is {share}× the interval: not overdue until {needed}.",
                "Trễ {late} là {share}× interval: chưa quá hạn cho tới {needed}.",
                late=late,
                share=share,
                needed=needed,
            )
        source = card.source
        if source is None:
            return t(
                "{late} late is {share}× the interval: overdue from {needed}.",
                "Trễ {late} là {share}× interval: quá hạn từ {needed}.",
                late=late,
                share=share,
                needed=needed,
            )
        if card.pressed == EASE_HARD:
            return t(
                "{late} late: overdue, and a measured Hard stays Hard.",
                "Trễ {late}: quá hạn, và Hard đo được vẫn là Hard.",
                late=late,
            )
        if self._rule.trusts(source):
            return t(
                "{late} late: overdue, but {source} is a trusted answer: the grade stands.",
                "Trễ {late}: quá hạn, nhưng {source} là câu trả lời đáng tin: điểm được "
                "giữ.",
                late=late,
                source=source.label,
            )
        return t(
            "{late} late: overdue, and {source} is not a trusted answer: Hard.",
            "Trễ {late}: quá hạn, và {source} không phải câu trả lời đáng tin: Hard.",
            late=late,
            source=source.label,
        )

    def _escalate_note(self, lowered: bool, escalated: bool, final: int) -> str:
        limit = self._settings.force_again_after_days
        if limit <= 0:
            if final == EASE_HARD and self._overdue():
                return t(
                    "Force Again off: Hard capped to {days}.",
                    "Force Again tắt: Hard bị giới hạn ở {days}.",
                    days=day_count(self._cap.limit(self._card.interval)),
                )
            return t(
                "Force Again off: Hard is never turned into Again.",
                "Force Again tắt: Hard không bao giờ thành Again.",
            )
        if self._card.source is not None:
            return t(
                "Only for a grade nothing measured: a measured grade never becomes Again.",
                "Chỉ với điểm không do đo đạc: điểm đo được không bao giờ thành Again.",
            )
        if not lowered:
            return t("Only for a grade it lowered.", "Chỉ với điểm vừa bị hạ.")
        hard = day_count(round(self._card.hard_days()))
        if escalated:
            return t(
                "Hard would still wait about {hard}: more than {limit}.",
                "Hard vẫn chờ khoảng {hard}: quá {limit}.",
                hard=hard,
                limit=day_count(limit),
            )
        return t(
            "Hard would wait about {hard}: not more than {limit}.",
            "Hard chờ khoảng {hard}: không quá {limit}.",
            hard=hard,
            limit=day_count(limit),
        )

    def _hard_cap_note(self, final: int, capped: Optional[int]) -> str:
        if final != EASE_HARD or not self._overdue():
            return t(
                "Only for a late card graded Hard.", "Chỉ với thẻ trễ được chấm Hard."
            )
        hard = day_count(round(self._card.hard_days()))
        cap = day_count(self._cap.limit(self._card.interval))
        if capped is not None:
            return t(
                "Hard would wait about {hard}: capped to {cap}.",
                "Hard sẽ chờ khoảng {hard}: bị giới hạn ở {cap}.",
                hard=hard,
                cap=cap,
            )
        return t(
            "Hard waits about {hard}: within the cap of {cap}.",
            "Hard chờ khoảng {hard}: trong giới hạn {cap}.",
            hard=hard,
            cap=cap,
        )

    def _outcome(self, final: int, capped: Optional[int]) -> str:
        card = self._card
        pressed_days = day_count(round(card.days_after(card.pressed)))
        if final == EASE_AGAIN:
            if card.pressed == EASE_AGAIN:
                return t(
                    "Your press stands: the card goes back to relearning.",
                    "Nút bạn nhấn được giữ nguyên: thẻ quay lại học lại (relearning).",
                )
            return t(
                "The card goes back to relearning instead of waiting about {days}.",
                "Thẻ quay lại học lại (relearning) thay vì chờ khoảng {days}.",
                days=pressed_days,
            )
        if final == card.pressed and capped is None:
            if card.source is not None:
                return t(
                    "The measured grade stands: the card waits about {days}.",
                    "Điểm đo được được giữ: thẻ chờ khoảng {days}.",
                    days=pressed_days,
                )
            return t(
                "Your press stands: the card waits about {days}.",
                "Nút bạn nhấn được giữ nguyên: thẻ chờ khoảng {days}.",
                days=pressed_days,
            )
        waits = capped if capped is not None else round(card.hard_days())
        return t(
            "The card waits about {hard} instead of about {days}.",
            "Thẻ chờ khoảng {hard} thay vì khoảng {days}.",
            hard=day_count(waits),
            days=pressed_days,
        )

    def _estimate_help(self) -> str:
        """How the days the page shows are estimated, worked through for this example card.

        The ⓘ after the outcome line: the same SM-2 sums :meth:`ExampleCard.days_after` makes,
        with the card's own numbers, and the cap's sum, so the reader can check every "about".
        """
        card = self._card
        interval, late = _plain(card.interval), _plain(card.late)
        return Help.written(
            what=[
                t(
                    "This page has no real card, so the days are estimated with Anki's default "
                    "SM-2 deck options: Starting ease 2.5, Hard interval 1.2, Easy bonus 1.3.",
                    "Trang này không có thẻ thật, nên số ngày được ước lượng theo tuỳ chọn deck "
                    "SM-2 mặc định của Anki: Starting ease 2.5, Hard interval 1.2, Easy bonus 1.3.",
                )
            ],
            why=[
                t(
                    "You can check every “about” this example shows.",
                    "Bạn có thể tự kiểm tra mọi con số “khoảng” mà ví dụ này hiện.",
                )
            ],
            formula=[
                t(
                    "Good: (interval + half the days late) × 2.5 = ({interval} + {late} / 2) × "
                    "2.5 ≈ {good}. Remembering a late card earns half the delay.",
                    "Good: (interval + một nửa số ngày trễ) × 2.5 = ({interval} + {late} / 2) × "
                    "2.5 ≈ {good}. Nhớ được một thẻ trễ thì được cộng một nửa số ngày trễ.",
                    interval=interval,
                    late=late,
                    good=day_count(round(card.days_after(3))),
                ),
                t(
                    "Hard: interval × 1.2, at least one day more = {hard}. Days late do not "
                    "count.",
                    "Hard: interval × 1.2, ít nhất thêm một ngày = {hard}. Ngày trễ không được "
                    "tính.",
                    hard=day_count(round(card.hard_days())),
                ),
                t(
                    "Easy: (interval + days late) × 2.5 × 1.3 = ({interval} + {late}) × 2.5 × "
                    "1.3 ≈ {easy}.",
                    "Easy: (interval + số ngày trễ) × 2.5 × 1.3 = ({interval} + {late}) × 2.5 × "
                    "1.3 ≈ {easy}.",
                    interval=interval,
                    late=late,
                    easy=day_count(round(card.days_after(_EASE_EASY))),
                ),
                self._cap_sum(interval),
            ],
            watch_out=[
                t(
                    "Other deck options, or FSRS, give other days. With FSRS a late Hard can "
                    "wait much longer than this: that is when the cap shortens it.",
                    "Tuỳ chọn deck khác, hoặc FSRS, sẽ cho số ngày khác. Với FSRS, Hard khi trễ "
                    "có thể chờ lâu hơn thế này nhiều: đó là lúc giới hạn rút ngắn nó.",
                ),
                t(
                    "Whether the card is overdue, whether Hard would wait too long, and the cap "
                    "follow the real rule.",
                    "Việc thẻ có bị coi là quá hạn không, Hard có chờ quá lâu không, và giới hạn "
                    "vẫn theo đúng quy tắc thật.",
                ),
            ],
        )

    def _cap_sum(self, interval: str) -> str:
        """The cap's sum with this card's numbers: the longest a late Hard waits."""
        factor = f"{self._settings.hard_cap_factor:g}"
        cap = day_count(self._cap.limit(self._card.interval))
        if self._settings.hard_cap_days > 0:
            return t(
                "Late Hard waits at most: {interval} × {factor}, at most {days} days and "
                "at least one day more than the interval = {cap}.",
                "Hard khi trễ chờ tối đa: {interval} × {factor}, tối đa {days} ngày và ít "
                "nhất thêm một ngày so với interval = {cap}.",
                interval=interval,
                factor=factor,
                days=self._settings.hard_cap_days,
                cap=cap,
            )
        return t(
            "Late Hard waits at most: {interval} × {factor}, at least one day more than "
            "the interval = {cap}.",
            "Hard khi trễ chờ tối đa: {interval} × {factor}, ít nhất thêm một ngày so với "
            "interval = {cap}.",
            interval=interval,
            factor=factor,
            cap=cap,
        )


def _plain(days: float) -> str:
    """A day count as the sums show it: ``10`` for a whole number, else ``12.5``."""
    return str(int(days)) if float(days).is_integer() else f"{days:g}"


def _grade(ease: int) -> dict[str, Any]:
    """A grade as the page draws it: its ease (which colour) and Anki's name for it."""
    return {"ease": ease, "name": EASE_NAMES.get(ease, str(ease))}


def _number(value: Any, default: float) -> float:
    """``value`` as a number, or ``default`` when it is not one (``True`` is not a number)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return float(value)
