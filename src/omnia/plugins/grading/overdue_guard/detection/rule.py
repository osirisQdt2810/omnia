"""Pure overdue-detection logic (no Anki imports — unit-testable).

A card is "overdue" when it is both sufficiently late in absolute days and late relative to
its interval. What happens to its grade depends on where the grade came from:

* a grade nothing measured (a button press, Auto Flip's Good) is lowered to Hard, or to Again
  when Force Again is on and Hard would still wait too long;
* a measured grade (:class:`~omnia.core.reviewer.ease_pipeline.MeasuredEase`) read off a
  trusted kind of answer (typed, spoken, a choice: the learner's ticks, ADR-094) stands: recall
  was proven after the delay. From any other source, Good or Easy is lowered to Hard. A
  measured grade is never turned into Again;
* Again is always left alone.

A late card that ends at Hard then has its wait capped (:class:`HardCap`, ``scheduling``).
"""

from __future__ import annotations

from typing import Optional

from omnia.core.language.i18n import t
from omnia.core.reviewer.ease_pipeline import EASE_NAMES, GraderStatus, GradeSource

EASE_AGAIN = 1
EASE_HARD = 2
EASE_GOOD = 3

_SECS_PER_DAY = 86_400


class OverdueRule:
    """Decides the forced ease for an overdue card."""

    def __init__(
        self,
        ratio: float,
        min_days: int,
        force_again_after_days: int,
        trusted: frozenset[GradeSource] = frozenset(),
    ) -> None:
        """Initialise the rule.

        Args:
            ratio: lateness / interval at/above which a card counts as overdue.
            min_days: minimum absolute days late before the rule can trigger.
            force_again_after_days: Force Again: for a grade nothing measured, if the
                predicted Hard interval exceeds this many days, force Again instead of Hard.
                0 disables this escalation.
            trusted: the sources whose measured Good or Easy on an overdue card stands.
        """
        self._ratio = ratio
        self._min_days = min_days
        self._force_again_after_days = force_again_after_days
        self._trusted = frozenset(trusted)

    def is_overdue(self, ivl_days: float, late_days: float) -> bool:
        """Return whether a card with these values counts as overdue."""
        if ivl_days <= 0 or late_days < self._min_days:
            return False
        return (late_days / ivl_days) >= self._ratio

    def overdue_from(self, ivl_days: float) -> float:
        """How many days late a card on this interval has to be to count as overdue."""
        return max(float(self._min_days), self._ratio * ivl_days)

    def trusts(self, source: Optional[GradeSource]) -> bool:
        """Whether a grade measured off ``source`` stands on an overdue card."""
        return source is not None and source in self._trusted

    def forced_ease(
        self,
        requested: int,
        ivl_days: float,
        late_days: float,
        hard_ivl_days: float,
        source: Optional[GradeSource] = None,
    ) -> Optional[int]:
        """Return the ease an overdue card should get, or None to leave ``requested`` as-is.

        Args:
            requested: the ease decided so far (1-4).
            ivl_days: the card's current interval, in days.
            late_days: how many days late the review is.
            hard_ivl_days: the interval (days) a Hard press would schedule; read only for a
                grade nothing measured (Force Again).
            source: what ``requested`` was measured off when it is a measured grade; None
                (or :attr:`GradeSource.BUTTON`) for a grade nothing measured.
        """
        if requested == EASE_AGAIN:
            return None  # respect an explicit Again — don't upgrade it
        if not self.is_overdue(ivl_days, late_days):
            return None
        if source is not None and source is not GradeSource.BUTTON:
            # Measured: never Again. A trusted Good/Easy stands; a measured Hard stays Hard
            # (its wait is capped after the answer).
            if requested == EASE_HARD or self.trusts(source):
                return None
            return EASE_HARD
        if (
            self._force_again_after_days > 0
            and hard_ivl_days > self._force_again_after_days
        ):
            return EASE_AGAIN
        return EASE_HARD

    def status(
        self,
        plugin_id: str,
        name: str,
        ivl_days: float,
        late_days: float,
        hard_ivl_days: float,
        *,
        ease: int = EASE_GOOD,
        source: Optional[GradeSource] = None,
        capped_days: Optional[int] = None,
    ) -> GraderStatus:
        """What this rule will do to a card with these values, for the learner to read.

        Args:
            ivl_days / late_days / hard_ivl_days: As for :meth:`forced_ease`;
                ``hard_ivl_days`` is only read when the card is overdue.
            ease: The grade reaching the rule: a Good press (what a preview assumes, the
                grade the rule exists to lower) or the measured grade staged for this answer.
            source: What that grade was measured off, or None when nothing measured it.
            capped_days: What a Hard on this card will wait after the cap, when the cap
                shortens Anki's Hard (:meth:`HardCap.shortened`); None when it does not.
        """
        lateness = _lateness(ivl_days, late_days)
        label = overdue_label()
        if not self.is_overdue(ivl_days, late_days):
            if ivl_days <= 0:
                reason = t(
                    "Not on a day interval yet.", "Thẻ chưa có interval tính theo ngày."
                )
            else:
                needed = self.overdue_from(ivl_days)
                reason = t(
                    "{lateness}; it counts as overdue from {needed} late.",
                    "{lateness}; thẻ tính là quá hạn khi trễ từ {needed}.",
                    lateness=lateness,
                    needed=day_count(needed),
                )
            return GraderStatus(
                plugin_id, name, label, not_overdue_state(), reason, applies=False
            )
        intervals = (
            ((EASE_HARD, capped_days * _SECS_PER_DAY),)
            if capped_days is not None
            else ()
        )
        forced = self.forced_ease(ease, ivl_days, late_days, hard_ivl_days, source)
        final = ease if forced is None else forced
        state, reason = self._explain(
            ease, final, source, lateness, hard_ivl_days, capped_days
        )
        acts = forced is not None or (final == EASE_HARD and capped_days is not None)
        return GraderStatus(
            plugin_id, name, label, state, reason, applies=acts, intervals=intervals
        )

    def _explain(
        self,
        ease: int,
        final: int,
        source: Optional[GradeSource],
        lateness: str,
        hard_ivl_days: float,
        capped_days: Optional[int],
    ) -> tuple[str, str]:
        """``(state, reason)`` for an overdue card graded ``ease``, ending at ``final``."""
        if final == EASE_AGAIN and ease == EASE_AGAIN:
            return (
                t("overdue: Again stands", "quá hạn: giữ Again"),
                t(
                    "{lateness}: Again is never changed.",
                    "{lateness}: Again không bao giờ bị đổi.",
                    lateness=lateness,
                ),
            )
        if final == EASE_AGAIN:
            return (
                _lowered_state(EASE_AGAIN),
                t(
                    "{lateness}: a grade nothing measured is lowered to Hard, and Hard "
                    "would still wait {hard} (over {limit}), so Again.",
                    "{lateness}: điểm không do đo đạc bị hạ xuống Hard, nhưng Hard vẫn chờ "
                    "tới {hard} (quá {limit} ngày), nên thành Again.",
                    lateness=lateness,
                    hard=day_count(hard_ivl_days),
                    limit=self._force_again_after_days,
                ),
            )
        if final != EASE_HARD:
            # Only a trusted measurement keeps Good or Easy on an overdue card.
            return (
                t(
                    "keeps measured {grade}",
                    "giữ điểm đo {grade}",
                    grade=EASE_NAMES[final],
                ),
                t(
                    "{lateness}; measured off {source}, a trusted answer: recall proven "
                    "after the delay, so the grade stands.",
                    "{lateness}; đo từ {source}, loại câu trả lời đáng tin: bạn vẫn nhớ sau "
                    "thời gian trễ, nên điểm được giữ.",
                    lateness=lateness,
                    source=(source or GradeSource.BUTTON).label,
                ),
            )
        state = (
            _lowered_state(EASE_HARD)
            if capped_days is None
            else capped_state(hard_ivl_days, capped_days)
        )
        return state, self._hard_reason(
            ease, source, lateness, hard_ivl_days, capped_days
        )

    def _hard_reason(
        self,
        ease: int,
        source: Optional[GradeSource],
        lateness: str,
        hard_ivl_days: float,
        capped_days: Optional[int],
    ) -> str:
        """Why an overdue card ends at Hard, and how long Hard then waits."""
        hard, cap = day_count(hard_ivl_days), day_count(capped_days or 0)
        if source is None or source is GradeSource.BUTTON:
            if capped_days is None:
                return t(
                    "{lateness}: a grade nothing measured is lowered to Hard.",
                    "{lateness}: điểm không do đo đạc bị hạ xuống Hard.",
                    lateness=lateness,
                )
            return t(
                "{lateness}: a grade nothing measured is lowered to Hard, and Hard waits "
                "{cap} instead of {hard}.",
                "{lateness}: điểm không do đo đạc bị hạ xuống Hard, và Hard chờ {cap} thay "
                "vì {hard}.",
                lateness=lateness,
                cap=cap,
                hard=hard,
            )
        if ease == EASE_HARD:
            if capped_days is None:
                return t(
                    "{lateness}: measured Hard, and Anki's wait is within the cap.",
                    "{lateness}: đo được Hard, và thời gian chờ của Anki nằm trong giới hạn.",
                    lateness=lateness,
                )
            return t(
                "{lateness}: measured Hard, and Hard waits {cap} instead of {hard}.",
                "{lateness}: đo được Hard, và Hard chờ {cap} thay vì {hard}.",
                lateness=lateness,
                cap=cap,
                hard=hard,
            )
        grade = EASE_NAMES[ease]
        if capped_days is None:
            return t(
                "{lateness}; {source} is not a trusted answer: {grade} is lowered to Hard.",
                "{lateness}; {source} không thuộc loại câu trả lời đáng tin: {grade} bị hạ "
                "xuống Hard.",
                lateness=lateness,
                source=source.label,
                grade=grade,
            )
        return t(
            "{lateness}; {source} is not a trusted answer: {grade} is lowered to Hard, and "
            "Hard waits {cap} instead of {hard}.",
            "{lateness}; {source} không thuộc loại câu trả lời đáng tin: {grade} bị hạ xuống "
            "Hard, và Hard chờ {cap} thay vì {hard}.",
            lateness=lateness,
            source=source.label,
            grade=grade,
            cap=cap,
            hard=hard,
        )


def overdue_label() -> str:
    """The grader's one-word token in a summary (the grading-status pill)."""
    return t("Overdue", "Quá hạn")


def not_overdue_state() -> str:
    """The state of a card the rule leaves alone."""
    return t("not overdue", "chưa quá hạn")


def capped_state(hard_ivl_days: float, capped_days: int) -> str:
    """``"Hard: 30 days → 12 days"``: Anki's Hard, then what the cap leaves of it."""
    return t(
        "Hard: {hard} → {cap}",
        "Hard: {hard} → {cap}",
        hard=day_count(hard_ivl_days),
        cap=day_count(capped_days),
    )


def _lowered_state(grade: int) -> str:
    return t("overdue → {grade}", "quá hạn → {grade}", grade=EASE_NAMES[grade])


def _lateness(ivl_days: float, late_days: float) -> str:
    """How late the review is, as the start of a sentence."""
    if late_days >= 1:
        return t(
            "{late} late on a {interval}-day interval",
            "Trễ {late} với interval {interval} ngày",
            late=day_count(late_days),
            interval=f"{round(ivl_days, 1):g}",
        )
    if late_days <= 0:
        return t("On time", "Đúng hạn")
    return t("Less than a day late", "Trễ chưa tới một ngày")


def day_count(value: float) -> str:
    """``"1 day"``, ``"2.4 days"``: a day count as a learner reads it."""
    shown = f"{round(value, 1):g}"
    if shown == "1":
        return t("{count} day", "{count} ngày", count=shown)
    return t("{count} days", "{count} ngày", count=shown)
