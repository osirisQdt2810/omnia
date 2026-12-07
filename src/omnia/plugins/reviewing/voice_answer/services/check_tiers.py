"""The answer check's slow tiers — meaning and AI feedback — merged into a result as they land."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.domain.check.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.domain.check.coverage import CoverageReport
from omnia.plugins.reviewing.voice_answer.integration.reviewer import ReviewerBridge
from omnia.plugins.reviewing.voice_answer.services.voice_result import VoiceResult

logger = get_logger("voice_answer")

MEANING_ENGLISH_ONLY = Text(
    "The meaning check reads English only, so it was skipped.",
    "Phần kiểm tra nghĩa chỉ đọc được tiếng Anh, nên đã được bỏ qua.",
)
#: What the panel says when a slower check fails, by tier.
_TIER_FAILED = {
    "meaning": Text(
        "The meaning check is unavailable: {error}",
        "Không kiểm tra nghĩa được: {error}",
    ),
    "feedback": Text(
        "AI feedback is unavailable: {error}", "Không lấy được nhận xét của AI: {error}"
    ),
}


class CheckTiers:
    """Runs the meaning and feedback tiers off the main thread, for the take that asked.

    Args:
        settings: The plugin's settings snapshot.
        checker: The answer-check tiers.
        bridge: The reviewer operations.
        live_result: The result a tier's answer belongs to, given ``(take, card_id)``; None
            once that take is over (a late answer is dropped).
        refresh: Redraws a result whose report or notes changed.
    """

    def __init__(
        self,
        settings: VoiceAnswerSettings,
        checker: AnswerChecker,
        bridge: ReviewerBridge,
        *,
        live_result: Callable[[int, Optional[int]], Optional[VoiceResult]],
        refresh: Callable[[VoiceResult], None],
    ) -> None:
        self._settings = settings
        self._checker = checker
        self._bridge = bridge
        self._live_result = live_result
        self._refresh = refresh

    def start(
        self, card: Any, result: VoiceResult, take: int, card_id: Optional[int]
    ) -> None:
        """Start every slow tier ``result`` wants, for ``take`` on the take's ``card_id``."""
        report = result.report
        if report is None:
            return
        if self._settings.semantic_check and not self._checker.wants_meaning(
            result.language
        ):
            result.notes.append(MEANING_ENGLISH_ONLY)
        if self._checker.wants_meaning(result.language):
            result.pending.add("meaning")
            self._run(
                take,
                card_id,
                "meaning",
                lambda: self._checker.meaning(report, result.transcript, result.answer),
            )
        if self._checker.wants_feedback:
            question = self._bridge.question_text(card)
            result.pending.add("feedback")
            self._run(
                take,
                card_id,
                "feedback",
                lambda: self._checker.feedback(
                    report, result.transcript, result.answer, question
                ),
            )

    def _run(
        self,
        take: int,
        card_id: Optional[int],
        tier: str,
        op: Callable[[], CoverageReport],
    ) -> None:
        def merged(report: CoverageReport) -> None:
            result = self._live_result(take, card_id)
            if result is None or result.report is None:
                return
            result.pending.discard(tier)
            if tier == "meaning":
                result.report = replace(report, feedback=result.report.feedback)
            else:
                result.report = replace(result.report, feedback=report.feedback)
            self._refresh(result)

        def failed(exc: Exception) -> None:
            logger.warning("voice_answer: %s tier failed: %s", tier, exc)
            result = self._live_result(take, card_id)
            if result is None:
                return
            result.pending.discard(tier)
            result.notes.append(_TIER_FAILED[tier].format(error=exc))
            self._refresh(result)

        self._bridge.run_in_background(op, merged, failed)
