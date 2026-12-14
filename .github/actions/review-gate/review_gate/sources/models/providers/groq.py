"""The ``groq`` chain entry: ``openai/gpt-oss-120b`` on Groq's free tier.

Quirks: the free tier allows about 8 000 tokens a minute, prompt and answer together, so a
request carries what that minute leaves after the answer allowance (about 5 000 tokens) and
the requests are paced to the minute window. Each asks for ``max_completion_tokens`` (Groq's
name) and a low reasoning effort, and a 429 that asks to retry within 65 seconds (the minute
window) is waited for (up to three times). gpt-oss answers with ``high``/``medium``/``low`` or
``error``/``warning``/``info`` as often as the prompt's words, and puts its reasoning in a
separate ``reasoning`` field that is never read as the answer.

Pure apart from the HTTP its base makes: stdlib only.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, ClassVar

from review_gate.findings.parser import FindingParser
from review_gate.sources.models.base import ModelSource
from review_gate.sources.registry import register


class GroqParser(FindingParser):
    """gpt-oss's answers on Groq: its severity words."""

    SEVERITIES: ClassVar[Mapping[str, str]] = {
        **FindingParser.SEVERITIES,
        "high": "Major",
        "error": "Major",
        "medium": "Minor",
        "warning": "Minor",
        "low": "Trivial",
        "info": "Trivial",
        "nit": "Trivial",
        "nitpick": "Trivial",
    }


@register
class GroqSource(ModelSource):
    """gpt-oss-120b on Groq."""

    NAME = "groq"
    LABEL = "Groq"
    BASE_URL = "https://api.groq.com/openai/v1"
    DEFAULT_MODEL = "openai/gpt-oss-120b"
    KEY_VARIABLE = "GROQ_API_KEY"
    CONTEXT_TOKENS = 120_000
    TOKENS_PER_MINUTE = 8_000
    TIMEOUT = 90
    RETRY_AFTER_MAX = 65
    MAX_TOKENS = 3_000
    PARSER = GroqParser

    def request(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        """``max_completion_tokens`` instead of ``max_tokens``, and a low reasoning effort."""
        body = super().request(messages)
        body["max_completion_tokens"] = body.pop("max_tokens")
        body["reasoning_effort"] = "low"
        return body
