"""An independent model asked whether a resolved finding is a defect (:class:`Adjudicator`).

The judges are the chain's model sources, in chain order (``openrouter``, ``groq``,
``gemini``); the one that raised the finding never judges it. Each is asked in turn for strict
JSON ``{"verdict": "valid"|"invalid", "reason": "..."}`` until one answers; a judge that cannot
(no key, a quota or rate limit, a 5xx, a timeout, an answer that is not that JSON) is skipped
with its reason. When none answers, :class:`NoAdjudicatorError` names every reason.

Pure apart from the judges' HTTP: stdlib only.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, ClassVar, Protocol

from review_gate.adjudication.verdict import INVALID, VALID, Adjudication
from review_gate.findings.text import ModelText
from review_gate.sources.models.chat import ProviderError


class Judge(Protocol):
    """A model source that can answer one chat request (:class:`ModelSource`)."""

    NAME: ClassVar[str]

    def ask(self, messages: list[dict[str, str]]) -> str: ...


class NoAdjudicatorError(Exception):
    """No judge could answer; ``str()`` names why, judge by judge."""


@dataclass(frozen=True)
class Dispute:
    """A resolved finding and what the adjudicator is shown about it."""

    #: The source that raised it (it never judges it).
    raiser: str
    severity: str
    path: str
    line: int
    #: The finding's comment as posted.
    finding: str
    #: The author's replies on the thread (empty when it was resolved silently).
    replies: str
    #: The numbered code around the location at the head.
    code: str
    head: str
    #: The hash of the code there and the replies: the verdict's cache key.
    key: str = ""
    #: Whether the code could be read at the head: a judge never rules without it.
    readable: bool = True


class Adjudicator:
    """Asks the judges in turn to rule on a :class:`Dispute`."""

    SYSTEM = (
        "You are an independent senior code reviewer adjudicating a dispute. Another"
        " automated reviewer flagged a Critical or Major defect in a pull request. The"
        " pull request's author resolved the review thread WITHOUT changing the flagged"
        " code, usually claiming the finding is not a defect. Read the finding, the"
        " author's reply and the current code, and decide whether the finding describes a"
        ' real defect in the current code. Answer "invalid" only when you are confident'
        " the finding is wrong (it misreads the code, or the problem is already handled);"
        ' when it is a real defect or you are unsure, answer "valid". Reply with strict'
        ' JSON only, no prose: {"verdict": "valid" or "invalid", "reason": "one or two'
        ' sentences"}.'
    )
    #: A leading reasoning block (only leading: the answer itself may quote such a tag).
    #: Whether the request shows the author's reply (an adjudication does; a confirmation
    #: before posting has none).
    ASKS_REPLY = True
    #: Whether its verdicts confirm a finding before it blocks (worded as such).
    CONFIRMS = False
    THINK = re.compile(r"^\s*<think>.*?</think>", re.DOTALL | re.IGNORECASE)
    REASON_LIMIT = 600

    def __init__(self, judges: Sequence[Judge]) -> None:
        self._judges = list(judges)

    def adjudicate(self, dispute: Dispute) -> Adjudication:
        """The first judge's verdict (never the raiser's); :class:`NoAdjudicatorError` when no
        judge could answer."""
        if not dispute.readable:
            raise NoAdjudicatorError(
                f"the flagged code of {dispute.path} could not be read or located at the"
                " head, so no model can judge it"
            )
        failures: list[str] = []
        for judge in self._judges:
            if dispute.raiser == judge.NAME:
                continue
            try:
                verdict, reason = self.parse(judge.ask(self.messages(dispute)))
            except (ProviderError, ValueError) as error:
                failures.append(f"{judge.NAME}: {error}"[:200])
                continue
            return Adjudication(
                judge.NAME, verdict, reason, dispute.head, dispute.key, self.CONFIRMS
            )
        if not failures:
            raise NoAdjudicatorError(
                f"no model provider in the chain other than {dispute.raiser}"
            )
        raise NoAdjudicatorError("; ".join(failures))

    def messages(self, dispute: Dispute) -> list[dict[str, str]]:
        """The request: the instructions, then the finding, the reply and the code."""
        reply = ""
        if self.ASKS_REPLY:
            reply = (
                "Author's reply when resolving it:\n"
                f"{dispute.replies or '(none: the thread was resolved without a reply)'}"
                "\n\n"
            )
        user = (
            f"Finding ({dispute.severity}) on {dispute.path}:{dispute.line}:\n"
            f"{dispute.finding}\n\n{reply}"
            f"Current code of {dispute.path} at the head, around line {dispute.line}:\n"
            f"{dispute.code}"
        )
        return [
            {"role": "system", "content": self.SYSTEM},
            {"role": "user", "content": user},
        ]

    @classmethod
    def parse(cls, text: str) -> tuple[str, str]:
        """``(verdict, reason)`` from an answer; :class:`ValueError` when it is not the
        asked JSON. The reason is one line, capped, and escaped (:class:`ModelText`): GitHub
        would eat a quoted ``<tag>``, and it can carry no HTML comment to forge a marker.
        """
        text = cls.THINK.sub("", text, count=1).strip()
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("malformed answer (no JSON object)")
        try:
            value: Any = json.loads(text[start : end + 1])
        except ValueError as error:
            raise ValueError(f"malformed answer ({error})") from error
        if not isinstance(value, dict):
            raise ValueError("malformed answer (not a JSON object)")
        verdict = str(value.get("verdict") or "").strip().lower()
        if verdict not in (VALID, INVALID):
            raise ValueError('malformed answer (no "valid"/"invalid" verdict)')
        reason = " ".join(str(value.get("reason") or "no reason given").split())
        return verdict, ModelText.escape(reason[: cls.REASON_LIMIT])
