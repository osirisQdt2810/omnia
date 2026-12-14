"""The ``gemini`` chain entry: Google's Gemini through its OpenAI-compatible endpoint (AI Studio key).

Quirks: Gemini Flash thinks before it answers, so a request gets ``reasoning_effort: low``, a
long timeout and a large output allowance (its thinking counts against ``max_tokens``). Its
context is about a million tokens and the free tier allows about 250 000 tokens a minute, so one
request carries up to 200 000 tokens of diff (a typical PR in one or two requests), paced to
the minute window. A quota 429 names its delay only in the body ("Please retry in 41s"), and
one within 65 seconds is waited for. Gemini names severities like Gemini Code
Assist does (``critical``/``high``/``medium``/``low``) as often as the prompt's words, and may
call the line ``line_number`` and the path ``file``.

Pure apart from the HTTP its base makes: stdlib only.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, ClassVar

from review_gate.findings.parser import FindingParser
from review_gate.sources.models.base import ModelSource
from review_gate.sources.registry import register


class GeminiParser(FindingParser):
    """Gemini's answers: Code Assist's severity words, and its own field names."""

    SEVERITIES: ClassVar[Mapping[str, str]] = {
        **FindingParser.SEVERITIES,
        "crit": "Critical",
        "blocker": "Critical",
        "high": "Major",
        "medium": "Minor",
        "low": "Trivial",
        "nit": "Trivial",
    }

    def normalise(self, item: dict[str, Any]) -> dict[str, Any]:
        """``line_number`` and ``file`` are Gemini's names for ``line`` and ``path``."""
        item = dict(item)
        item.setdefault("line", item.get("line_number"))
        item.setdefault("path", item.get("file"))
        return item


@register
class GeminiSource(ModelSource):
    """Gemini Flash on AI Studio's free tier."""

    NAME = "gemini"
    LABEL = "Gemini"
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
    DEFAULT_MODEL = "gemini-3.5-flash"
    KEY_VARIABLE = "GEMINI_API_KEY"
    CONTEXT_TOKENS = 200_000
    TOKENS_PER_MINUTE = 250_000
    TIMEOUT = 240
    RETRY_AFTER_MAX = 65
    MAX_TOKENS = 16_384
    PARSER = GeminiParser

    def request(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        """Low thinking effort: a review needs a careful read, not a long deliberation."""
        return {**super().request(messages), "reasoning_effort": "low"}
