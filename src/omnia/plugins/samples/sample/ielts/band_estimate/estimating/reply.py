"""The model's reply as a band estimate: :class:`BandEstimate` (pure).

Nothing in a reply is taken on trust: every judged criterion must have a band from 0 to 9, the
overall band is worked out here, and a fault is kept only when it quotes the learner's own
words, so an invented mistake is never shown.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.intelligence.providers.llm import JsonReply, ReplyError
from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.answer import (
    ExamAnswer,
)
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.criteria import (
    CriteriaSet,
)

#: The most faults shown.
MAX_FAULTS = 3


@dataclass(frozen=True)
class Fault:
    """One thing to fix: the learner's own words, the same said better, and why."""

    quote: str
    better: str
    why: str


@dataclass(frozen=True)
class BandEstimate:
    """The bands of the judged criteria, by key, with a reason each, and the main faults."""

    bands: Mapping[str, int]
    reasons: Mapping[str, str]
    faults: tuple[Fault, ...]

    @classmethod
    def parse(
        cls, reply: str, criteria: CriteriaSet, answer: ExamAnswer
    ) -> BandEstimate:
        """Read ``reply`` (tolerates a ```json fence or a sentence around the object).

        Raises:
            ReplyError: No JSON object, or a judged criterion without a band from 0 to 9:
                a guessed band would look as good as a real one.
        """
        data = JsonReply.object(reply, "criteria")
        found = data.get("criteria")
        rows = found if isinstance(found, Mapping) else {}
        bands: dict[str, int] = {}
        reasons: dict[str, str] = {}
        for criterion in criteria.judged():
            row = rows.get(criterion.key)
            row = row if isinstance(row, Mapping) else {}
            band = cls._band(row.get("band"))
            if band is None:
                raise ReplyError(
                    Text(
                        "the reply has no band for {criterion}",
                        "câu trả lời không có band cho {criterion}",
                    ).format(criterion=criterion.name)
                )
            bands[criterion.key] = band
            reasons[criterion.key] = JsonReply.line(row.get("reason"))
        return cls(bands, reasons, cls._faults(data.get("faults"), answer))

    @property
    def overall(self) -> float:
        """The mean of the bands to the nearest half, a quarter going up."""
        mean = sum(self.bands.values()) / len(self.bands)
        return math.floor(mean * 2 + 0.5) / 2

    def payload(self) -> dict[str, Any]:
        """The JSON-ready shape."""
        return {
            "overall": f"{self.overall:.1f}",
            "bands": dict(self.bands),
            "reasons": dict(self.reasons),
            "faults": [
                {"quote": f.quote, "better": f.better, "why": f.why}
                for f in self.faults
            ],
        }

    # --- reading ---------------------------------------------------------------------------
    @staticmethod
    def _band(value: Any) -> Optional[int]:
        """A band from 0 to 9, a half going down to the whole band; None for anything else."""
        if isinstance(value, bool):
            return None
        try:
            band = float(value)
        except (TypeError, ValueError):
            return None
        return math.floor(band) if 0 <= band <= 9 else None

    @staticmethod
    def _faults(value: Any, answer: ExamAnswer) -> tuple[Fault, ...]:
        """The first few faults that quote what the learner wrote or said."""
        faults = []
        for row in value if isinstance(value, list) else []:
            if not isinstance(row, Mapping):
                continue
            fault = Fault(
                *(JsonReply.line(row.get(key)) for key in ("quote", "better", "why"))
            )
            said = JsonReply.quotes(fault.quote, answer.text)
            if said and (fault.better or fault.why):
                faults.append(fault)
        return tuple(faults[:MAX_FAULTS])
