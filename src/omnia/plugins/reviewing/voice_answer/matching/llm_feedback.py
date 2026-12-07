"""Tier 3 of the spoken-answer check: a language model's verdict (prompt + parse, pure).

Optional and off by default: it sends the transcript and the model answer to whichever LLM the
learner configured for Omnia (Smart Notes' provider), so it costs a request and the text leaves
the machine. What it adds is judgement — "you covered the trade-off but never gave an example"
— returned as covered points, missed points and one suggestion. It is shown, never graded: a
model's opinion is not a measurement, and FSRS should not learn from one (ADR-023).

The provider is injected (anything with ``generate_text``), so tests pass a fake.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Optional, Protocol

from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer

#: Low: the same answer should get the same verdict on Tuesday as on Monday.
TEMPERATURE = 0.2
_MAX_POINTS = 6
_MAX_CHARS = 4000

_SYSTEM = (
    "You are a concise speaking coach. You compare a learner's spoken answer (a speech-to-"
    "text transcript, so ignore punctuation, casing and small recognition slips) with a "
    "model answer. Reply with JSON only."
)


class TextGenerator(Protocol):
    """The slice of an LLM provider this tier uses."""

    def generate_text(
        self,
        prompt: str,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Return the model's completion for ``prompt``."""
        ...


class FeedbackError(ValueError):
    """The model answered, but not with a verdict that can be read."""


@dataclass(frozen=True)
class Feedback:
    """The model's verdict on one spoken answer."""

    covered: tuple[str, ...]
    missed: tuple[str, ...]
    suggestion: str

    def payload(self) -> dict[str, Any]:
        """The JSON-ready shape the panel reads."""
        return {
            "covered": list(self.covered),
            "missed": list(self.missed),
            "suggestion": self.suggestion,
        }


class LLMFeedback:
    """Tier 3: asks a language model which points the spoken answer covered."""

    def __init__(self, llm: TextGenerator) -> None:
        self._llm = llm

    def check(
        self, transcript: str, answer: ModelAnswer, *, question: str = ""
    ) -> Feedback:
        """Return the model's verdict.

        Raises:
            ProviderError: When the provider fails.
            FeedbackError: When its reply cannot be read.
        """
        reply = self._llm.generate_text(
            self.prompt(transcript, answer, question=question),
            system=_SYSTEM,
            temperature=TEMPERATURE,
            max_tokens=400,
        )
        return self.parse(reply)

    @staticmethod
    def prompt(transcript: str, answer: ModelAnswer, *, question: str = "") -> str:
        """The request: question, model answer, key phrases, transcript, and the JSON shape."""
        lines = []
        if question:
            lines += ["QUESTION:", question[:_MAX_CHARS], ""]
        lines += ["MODEL ANSWER:", (answer.text or "(none)")[:_MAX_CHARS], ""]
        if answer.key_phrases:
            lines += ["KEY PHRASES:", *(f"- {p}" for p in answer.key_phrases), ""]
        lines += [
            "LEARNER SAID (transcript):",
            transcript[:_MAX_CHARS],
            "",
            "List the key points of the model answer the learner covered (in their own words "
            "or not) and the ones they missed, then ONE short suggestion (max 25 words) for "
            'the next attempt. JSON only: {"covered": ["..."], "missed": ["..."], '
            '"suggestion": "..."}',
        ]
        return "\n".join(lines)

    @staticmethod
    def parse(reply: str) -> Feedback:
        """Read the verdict out of a reply (tolerates a ```json fence or a lead-in sentence).

        Raises:
            FeedbackError: When there is no JSON object with the expected keys.
        """
        text = (reply or "").strip()
        fenced = re.search(r"```(?:json)?\s*(.+?)\s*```", text, re.S)
        if fenced:
            text = fenced.group(1).strip()
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise FeedbackError("the reply holds no JSON object")
        try:
            data = json.loads(text[start : end + 1])
        except ValueError as exc:
            raise FeedbackError(f"the reply is not valid JSON ({exc})") from exc
        if not isinstance(data, dict):
            raise FeedbackError("the reply is not a JSON object")
        return Feedback(
            covered=_points(data.get("covered")),
            missed=_points(data.get("missed")),
            suggestion=str(data.get("suggestion") or "").strip()[:300],
        )


def _points(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(str(v).strip() for v in value if str(v).strip())[:_MAX_POINTS]
