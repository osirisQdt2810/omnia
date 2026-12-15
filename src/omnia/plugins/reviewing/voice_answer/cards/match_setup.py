"""How a card's spoken answer is matched and what a repair costs (pure).

:class:`MatchSetup` is one card's answer-matching setup: the strategy, its tolerance
(:class:`~omnia.plugins.reviewing.voice_answer.matching.strategies.contract.MatchLimits`), the
highest grade of a self-corrected answer, and the per-repair step. Voice Answer's global
settings are the defaults; a card's setup overrides them all at once under Advanced in Fields
per note type, with "Override answer matching" ticked (``match_override``). A value this build
does not know (a newer build's strategy, a number out of range) reads as the global one.

The per-repair step (``repair_step``): ``0`` is off; ``N`` lowers a self-corrected grade one
more step for every N repairs, down to Again (2: an answer repaired twice drops one step).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from pydantic import Field

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.matching.grading import (
    EASE_HARD,
    SELF_CORRECTED_GRADES,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    DEFAULT_STRATEGY,
    STRATEGIES,
    MatchLimits,
)

#: The global strategy's line on the form.
STRATEGY_HELP = Text(
    "How a short answer is found in what you said. A card may override it (Fields per "
    "note type › Advanced).",
    "Cách tìm đáp án ngắn trong lời bạn nói. Từng thẻ có thể đặt riêng (Field theo từng "
    "note type › Nâng cao).",
)
#: The most a per-repair step may be.
MAX_REPAIR_STEP = 5
#: The global per-repair step, declared here beside what reads it and assigned in the
#: settings model (a new key, ADR-010: an older build ignores it and has no step).
REPAIR_STEP = Field(
    0,
    ge=0,
    le=MAX_REPAIR_STEP,
    title=Text("One step lower every … repairs", "Thấp thêm một bậc sau mỗi … lần sửa"),
    off_label=Text("Off", "Tắt"),
    on_value=2,
    section=Text("Grading", "Chấm điểm"),
    requires="grade_from_coverage",
    description=Text(
        "A self-corrected answer drops one more grade for every this many repairs (2: "
        "repaired twice, Hard becomes Again). Off: Self-corrected answers alone decides.",
        "Câu trả lời tự sửa bị hạ thêm một bậc sau mỗi chừng này lần sửa (2: sửa hai lần "
        "thì Hard thành Again). Tắt: chỉ theo Câu trả lời tự sửa.",
    ),
)


@dataclass(frozen=True)
class MatchSetup:
    """One card's answer matching.

    Attributes:
        strategy: The matching strategy's id.
        limits: Its tolerance (tries, phrase coverage, extra words).
        self_corrected: The highest ease of a self-corrected answer (Hard or Good).
        repair_step: Repairs per extra step down (0: none).
    """

    strategy: str = DEFAULT_STRATEGY
    limits: MatchLimits = field(default_factory=MatchLimits)
    self_corrected: int = EASE_HARD
    repair_step: int = 0

    @classmethod
    def of(cls, settings: Any, setup: Mapping[str, Any]) -> MatchSetup:
        """The setup of a card: its own values when it overrides, else the global ones."""
        own: Mapping[str, Any] = setup if setup.get("match_override") is True else {}
        strategy = _pick(own, settings, "match_strategy", lambda v: v in STRATEGIES)
        attempts = _pick(own, settings, "max_attempts", lambda v: _int(v) and v >= 1)
        coverage = _pick(own, settings, "match_coverage", lambda v: _num(v, 0.0, 1.0))
        grade = _pick(own, settings, "self_corrected_grade", SELF_CORRECTED_GRADES.get)
        step = _pick(
            own, settings, "repair_step", lambda v: _int(v) and v <= MAX_REPAIR_STEP
        )
        return cls(
            strategy if strategy in STRATEGIES else DEFAULT_STRATEGY,
            MatchLimits(
                int(attempts), float(coverage), float(settings.extra_token_cap)
            ),
            SELF_CORRECTED_GRADES.get(grade, EASE_HARD),
            max(int(step or 0), 0),
        )


def _pick(own: Mapping[str, Any], settings: Any, key: str, valid: Any) -> Any:
    """The card's own ``key`` when it is a valid value, else the global one."""
    value = own.get(key)
    return value if value is not None and valid(value) else getattr(settings, key)


def _int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _num(value: Any, low: float, high: float) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and low < value <= high
    )
