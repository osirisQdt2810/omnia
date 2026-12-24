"""A part answered on the page, as the page reports it: :class:`PartReport`.

The card's page sends ``omnia:step_through:part`` with what the learner gave for part k: the words
said (``said``, with how long before the first sound when the voice measured it), typed
(``typed``), the option picked (``choice``), nothing (``skipped``) or an answer to themself
(``self``). It is template code a learner may edit, so the report is checked and never trusted.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.plugins.samples.sample.shared_features.step_through.scoring import (
    KINDS,
)

#: Longer than any part's answer: a report past it is refused.
MAX_TEXT = 5000


@dataclass(frozen=True)
class PartReport:
    """One part's answer, as reported.

    Attributes:
        card_id: The card it was given on.
        index: The part, from 0.
        kind: How it was answered (``said``, ``typed``, ``choice``, ``skipped``, ``self``).
        text: What was said or typed (``""``: nothing).
        option: The option picked, for a choice (-1: none).
        latency_s: Seconds before the first sound, for a part said (None: not measured).
    """

    card_id: int
    index: int
    kind: str
    text: str = ""
    option: int = -1
    latency_s: Optional[float] = None

    @classmethod
    def parse(cls, data: Mapping[str, Any]) -> Optional[PartReport]:
        """The report in a page's message (its JSON ``data``), or None when it is not one."""
        try:
            card_id = int(data["card_id"])
            index = int(data["k"])
            kind = str(data["kind"])
            option = int(data.get("option", -1))
            latency = data.get("latency_s")
            latency_s = None if latency is None else float(latency)
        except (KeyError, TypeError, ValueError):
            return None
        text = data.get("text", "")
        if kind not in KINDS or index < 0 or not isinstance(text, str):
            return None
        if len(text) > MAX_TEXT or (latency_s is not None and latency_s < 0):
            return None
        return cls(card_id, index, kind, text.strip(), option, latency_s)
