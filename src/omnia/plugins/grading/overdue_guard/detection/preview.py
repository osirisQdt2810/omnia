"""What Overdue Guard does to one example card, step by step: its settings page's grade path.

The preview on Overdue Guard's page walks an example card — an interval, how late it is, the
button pressed — through the rule as the reviewer applies it: the cap to Hard, then the
escalation to Again, then what Anki receives. It is the real :class:`OverdueRule`, so the page
can never say something the reviewer would not do.

The one thing the rule does not know is the interval each grade gives: that is Anki's
scheduler, which a settings page has no card for. :class:`ExampleCard` estimates it with Anki's
default SM-2 factors, and the page says "about" wherever one is shown.

Pure: no ``aqt``/``anki`` imports, so it unit-tests headless.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import t
from omnia.core.reviewer.ease_pipeline import EASE_NAMES
from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings
from omnia.plugins.grading.overdue_guard.detection.rule import (
    EASE_AGAIN,
    EASE_HARD,
    OverdueRule,
    day_count,
)

#: Anki's default SM-2 factors (deck options: Hard interval, starting ease, Easy bonus). Only
#: for the estimate the preview labels as one; FSRS schedules differently.
_HARD_FACTOR = 1.2
_EASE_FACTOR = 2.5
_EASY_BONUS = 1.3

_EASE_EASY = 4


@dataclass(frozen=True)
class ExampleCard:
    """The example the preview offers: an interval, how late it is, and the button pressed.

    Attributes:
        interval: The card's interval, in days (at least 1).
        late: Days past its due date (0 = on time).
        pressed: The ease pressed, 1-4.
    """

    interval: float = 10.0
    late: float = 9.0
    pressed: int = 3

    @classmethod
    def of(cls, example: Mapping[str, Any]) -> ExampleCard:
        """The example the page sent; a missing or unreadable value keeps its default."""
        default = cls()
        return cls(
            interval=max(1.0, _number(example.get("interval"), default.interval)),
            late=max(0.0, _number(example.get("late"), default.late)),
            pressed=min(
                _EASE_EASY, max(EASE_AGAIN, int(_number(example.get("pressed"), 3)))
            ),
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
        )

    def payload(self) -> dict[str, Any]:
        """The path as the page draws it, in the interface language.

        Each step is ``{"applies", "ease", "name", "note"}``: whether it acts on this card, the
        grade after it, and one line saying why. ``outcome`` says what the final grade means
        for the card.
        """
        card = self._card
        forced = self._rule.forced_ease(
            card.pressed, card.interval, card.late, card.hard_days()
        )
        final = card.pressed if forced is None else forced
        capped = forced is not None
        cap_ease = EASE_HARD if capped else card.pressed
        escalated = forced == EASE_AGAIN
        return {
            "pressed": _grade(card.pressed),
            "cap": {**_grade(cap_ease), "applies": capped, "note": self._cap_note()},
            "escalate": {
                **_grade(final if escalated else cap_ease),
                "applies": escalated,
                "note": self._escalate_note(capped, escalated),
            },
            "final": _grade(final),
            "outcome": self._outcome(final),
            "estimate": self._estimate_help(),
        }

    def _cap_note(self) -> str:
        card = self._card
        if card.pressed == EASE_AGAIN:
            return t("Again is never changed.", "Again không bao giờ bị đổi.")
        share = f"{card.late / card.interval:.1f}"
        needed = day_count(self._rule.overdue_from(card.interval))
        if self._rule.is_overdue(card.interval, card.late):
            return t(
                "{late} late is {share}× the interval: overdue from {needed}.",
                "Trễ {late} là {share}× interval: quá hạn từ {needed}.",
                late=day_count(card.late),
                share=share,
                needed=needed,
            )
        return t(
            "{late} late is {share}× the interval: not overdue until {needed}.",
            "Trễ {late} là {share}× interval: chưa quá hạn cho tới {needed}.",
            late=day_count(card.late),
            share=share,
            needed=needed,
        )

    def _escalate_note(self, capped: bool, escalated: bool) -> str:
        limit = self._settings.force_again_after_days
        if limit <= 0:
            return t(
                "Off: Hard is never turned into Again.",
                "Tắt: Hard không bao giờ thành Again.",
            )
        if not capped:
            return t("Only for a grade it capped.", "Chỉ với điểm vừa bị hạ.")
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

    def _outcome(self, final: int) -> str:
        card = self._card
        pressed_days = day_count(round(card.days_after(card.pressed)))
        if final == card.pressed:
            if final == EASE_AGAIN:
                return t(
                    "Your press stands: the card goes back to relearning.",
                    "Nút bạn nhấn được giữ nguyên: thẻ quay lại học lại (relearning).",
                )
            return t(
                "Your press stands: the card waits about {days}.",
                "Nút bạn nhấn được giữ nguyên: thẻ chờ khoảng {days}.",
                days=pressed_days,
            )
        if final == EASE_AGAIN:
            return t(
                "The card goes back to relearning instead of waiting about {days}.",
                "Thẻ quay lại học lại (relearning) thay vì chờ khoảng {days}.",
                days=pressed_days,
            )
        return t(
            "The card waits about {hard} instead of about {days}.",
            "Thẻ chờ khoảng {hard} thay vì khoảng {days}.",
            hard=day_count(round(card.hard_days())),
            days=pressed_days,
        )

    def _estimate_help(self) -> str:
        """How the days the page shows are estimated, worked through for this example card.

        The ⓘ after the outcome line: the same SM-2 sums :meth:`ExampleCard.days_after` makes,
        with the card's own numbers, so the reader can check every "about".
        """
        card = self._card
        interval, late = _plain(card.interval), _plain(card.late)
        return "\n\n".join(
            (
                t(
                    "This page has no real card, so the days are estimated with Anki's default "
                    "SM-2 deck options: Starting ease 2.5, Hard interval 1.2, Easy bonus 1.3.",
                    "Trang này không có thẻ thật, nên số ngày được ước lượng theo tuỳ chọn deck "
                    "SM-2 mặc định của Anki: Starting ease 2.5, Hard interval 1.2, Easy bonus 1.3.",
                ),
                t(
                    "• Good: (interval + half the days late) × 2.5 = ({interval} + {late} / 2) × "
                    "2.5 ≈ {good}. Remembering a late card earns half the delay.\n"
                    "• Hard: interval × 1.2, at least one day more = {hard}. Days late do not "
                    "count.\n"
                    "• Easy: (interval + days late) × 2.5 × 1.3 = ({interval} + {late}) × 2.5 × "
                    "1.3 ≈ {easy}.",
                    "• Good: (interval + một nửa số ngày trễ) × 2.5 = ({interval} + {late} / 2) × "
                    "2.5 ≈ {good}. Nhớ được một thẻ trễ thì được cộng một nửa số ngày trễ.\n"
                    "• Hard: interval × 1.2, ít nhất thêm một ngày = {hard}. Ngày trễ không được "
                    "tính.\n"
                    "• Easy: (interval + số ngày trễ) × 2.5 × 1.3 = ({interval} + {late}) × 2.5 × "
                    "1.3 ≈ {easy}.",
                    interval=interval,
                    late=late,
                    good=day_count(round(card.days_after(3))),
                    hard=day_count(round(card.hard_days())),
                    easy=day_count(round(card.days_after(_EASE_EASY))),
                ),
                t(
                    "Other deck options, or FSRS, give other days. Whether the card is overdue, "
                    "and whether Hard would wait too long, follow the real rule.",
                    "Tuỳ chọn deck khác, hoặc FSRS, sẽ cho số ngày khác. Việc thẻ có bị coi là "
                    "quá hạn không, và Hard có chờ quá lâu không, vẫn theo đúng quy tắc thật.",
                ),
            )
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
