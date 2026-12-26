"""Pure auto-flip helpers (no Anki imports — unit-testable)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from omnia.core.language.i18n import shortcut_label, t
from omnia.core.reviewer.ease_pipeline import GraderStatus

if TYPE_CHECKING:
    from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

_EASE_GOOD = 3


def delay_ms(seconds: float) -> int:
    """Convert a (non-negative) delay in seconds to whole milliseconds."""
    return max(0, round(seconds * 1000))


def effective_delays(
    settings: AutoFlipSettings, deck_id: object
) -> tuple[bool, int, int]:
    """Resolve the auto-flip behaviour for one deck.

    Mirrors the reference add-on's two-flag deck gate. A per-deck override (keyed by
    ``str(deck_id)`` in ``settings.per_deck``) decides how the deck behaves:

    * ``use_global=True`` → the deck is on but defers to the *global* delays (the
      reference's ``use_general``); the override's own delays are ignored.
    * ``use_global=False`` + ``enabled=True`` → the deck is on and uses the override's
      delays (the reference's ``use_deck``).
    * ``use_global=False`` + ``enabled=False`` → auto-flip is off for this deck.

    With no override row the global delays apply and the deck is on (the plugin being on
    == enabled). The feature has no global ``enabled`` flag — only per-deck overrides can
    switch a deck off.

    Args:
        settings: The auto-flip settings (global delays + per-deck overrides).
        deck_id: The current card's deck id (coerced to ``str`` for the lookup).

    Returns:
        ``(enabled, question_delay_ms, answer_delay_ms)``. ``enabled=False`` means "skip
        auto-flip for this deck".
    """
    global_delays = (
        delay_ms(settings.delay_question_seconds),
        delay_ms(settings.delay_answer_seconds),
    )
    override = settings.per_deck.get(str(deck_id)) if deck_id is not None else None
    if override is None:
        return (True, *global_delays)
    if override.use_global:
        return (True, *global_delays)
    if not override.enabled:
        return (False, *global_delays)
    return (
        True,
        delay_ms(override.delay_question_seconds),
        delay_ms(override.delay_answer_seconds),
    )


def describe_deck(
    settings: AutoFlipSettings, deck_id: int, own_modes: tuple[str, ...] = ()
) -> str:
    """How Auto Flip acts on one deck, in English, for the Assistant (ADR-058).

    Read the way :func:`effective_delays` reads it, so the Assistant and the reviewer cannot
    disagree: a deck's own row, or the global delays. Semi-auto move on never flips the
    question; Semi-auto flip never moves on from the answer. The mode said is the
    feature-wide one: a deck holds cards of any note type, so the note types and cards with a
    mode of their own (``own_modes``, named) are listed as acting by it instead.
    """
    enabled, question_ms, answer_ms = effective_delays(settings, deck_id)
    row = settings.per_deck.get(str(deck_id))
    if not enabled:
        return "off on this deck: its per-deck row switches it off"
    question = (
        f"question {question_ms / 1000:g} s, "
        if settings.flips_question
        else "question revealed by you (semi-auto mode), "
    )
    delays = (
        f"{question}answer {answer_ms / 1000:g} s, then Good"
        if settings.grades_answer
        else f"{question}answer moved on by you (semi-auto flip mode)"
    )
    if own_modes:
        delays += f"; a mode of their own on {', '.join(own_modes)}"
    if row is None:
        return f"no per-deck row: the global delays apply ({delays})"
    if row.use_global:
        return f"its per-deck row uses the global delays ({delays})"
    return f"its per-deck row sets its own delays ({delays})"


# SRT-style timestamp: HH:MM:SS,mmm or HH:MM:SS.mmm (comma or dot before milliseconds).
_SRT_TIMESTAMP_RE = re.compile(r"\d{2}:\d{2}:\d{2}[.,]\d{3}")
# The reference's "myview.mpv" clip player passes the clip bounds as --range=START-END.
_MPV_RANGE_MARKERS = ("myview.mpv", "--range=")


def _srt_to_seconds(timestamp: str) -> float:
    """Convert an ``HH:MM:SS,mmm`` / ``HH:MM:SS.mmm`` timestamp to seconds."""
    hours, minutes, rest = timestamp.split(":", 2)
    seconds, millis = re.split(r"[.,]", rest, maxsplit=1)
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(millis) / 1000.0


def parse_mpv_range_extra_seconds(av_arg_or_command: str) -> float:
    """Return the total clip duration (seconds) encoded in an mpv ``--range=`` argument.

    The reference's external "myview.mpv" player receives the clip bounds as
    ``--range=HH:MM:SS,mmm-HH:MM:SS,mmm`` (SRT-style timestamps). Anki cannot know the clip
    length ahead of time, so the wait is extended by the clip's ``end - start`` duration to
    keep auto-flip from firing before the clip finishes. Timestamps are read in document
    order and paired (start, end), summing every pair — matching the reference's
    ``get_mpv_view_add_time``.

    A string without both ``myview.mpv`` and ``--range=`` (or without timestamps) yields
    ``0.0``. This is a pure parser; the feature glue supplies the card's audio command.

    Args:
        av_arg_or_command: An mpv command line / av-tag argument string to inspect.

    Returns:
        The summed clip duration in seconds (``0.0`` when no range is present).
    """
    if not all(marker in av_arg_or_command for marker in _MPV_RANGE_MARKERS):
        return 0.0
    stamps = _SRT_TIMESTAMP_RE.findall(av_arg_or_command)
    total = 0.0
    for index in range(0, len(stamps) - 1, 2):
        start = _srt_to_seconds(stamps[index])
        end = _srt_to_seconds(stamps[index + 1])
        total += end - start
    return total


@dataclass(frozen=True)
class FlipState:
    """Auto Flip's runtime state for the card on screen, as far as its grade is concerned.

    Attributes:
        active: The session toggle (Ctrl+J) is on.
        deck_enabled: The card's home deck auto-flips (no override switched it off).
        flips_question: The question is flipped for the learner (not ``semi_auto``).
        grades_answer: The answer is moved on from for the learner (not ``semi_auto_flip``).
        question_ms / answer_ms: The delays that apply to this card's deck.
        cancelled: The learner pressed Enter to cancel the pending flip or grade.
        left_to_learner: The card is one its learner grades (``leave_grade``).
    """

    active: bool
    deck_enabled: bool
    flips_question: bool
    question_ms: int
    answer_ms: int
    cancelled: bool = False
    grades_answer: bool = True
    left_to_learner: bool = False

    def status(self, plugin_id: str, name: str) -> GraderStatus:
        """Whether Auto Flip will grade this card Good by timer, and if not, why not."""

        def off(state: str, reason: str) -> GraderStatus:
            label = t("Auto-flip", "Tự lật")
            return GraderStatus(plugin_id, name, label, state, reason, False)

        if not self.active:
            keys = shortcut_label("Ctrl+J")
            return off(
                t("paused ({keys})", "tạm dừng ({keys})", keys=keys),
                t(
                    "Auto Flip starts paused each session; press {keys} to let it grade "
                    "Good by timer.",
                    "Auto Flip bắt đầu ở trạng thái tạm dừng mỗi phiên; nhấn {keys} để nó "
                    "tự chấm Good theo giờ.",
                    keys=keys,
                ),
            )
        if not self.deck_enabled:
            return off(
                t("off for this deck", "tắt ở deck này"),
                t(
                    "This deck's Auto Flip override is off.",
                    "Thiết lập riêng của deck này đã tắt Auto Flip.",
                ),
            )
        if self.left_to_learner:
            return off(
                t("you grade this card", "bạn tự chấm thẻ này"),
                t(
                    "Auto Flip times this card, and leaves the button on its back to you.",
                    "Auto Flip tính giờ cho thẻ này, và để bạn tự nhấn nút ở mặt sau.",
                ),
            )
        if self.cancelled:
            return off(
                t("cancelled (Enter)", "đã hủy (Enter)"),
                t(
                    "You pressed Enter: this card waits for your own answer.",
                    "Bạn đã nhấn Enter: thẻ này chờ bạn tự trả lời.",
                ),
            )
        question, answer = f"{self.question_ms / 1000:g}", f"{self.answer_ms / 1000:g}"
        if not self.grades_answer:
            return off(
                t("you move on", "bạn tự qua thẻ"),
                t(
                    "Semi-auto: flip only: the question flips after {question} s; you "
                    "move on from the answer yourself.",
                    "Bán tự động: chỉ tự lật: câu hỏi tự lật sau {question} s; bạn tự qua "
                    "thẻ ở đáp án.",
                    question=question,
                ),
            )
        if self.flips_question:
            flow = t(
                "Flips the question after {question} s, then the answer is graded Good "
                "after {answer} s. Enter cancels.",
                "Lật câu hỏi sau {question} s, rồi đáp án được chấm Good sau {answer} s. "
                "Nhấn Enter để hủy.",
                question=question,
                answer=answer,
            )
        else:
            flow = t(
                "You flip the question; the answer is graded Good after {answer} s. "
                "Enter cancels.",
                "Bạn tự lật câu hỏi; đáp án được chấm Good sau {answer} s. "
                "Nhấn Enter để hủy.",
                answer=answer,
            )
        return GraderStatus(
            plugin_id,
            name,
            t("Auto-flip Good", "Tự lật Good"),
            t("will grade Good", "sẽ chấm Good"),
            flow,
            presses=_EASE_GOOD,
        )
