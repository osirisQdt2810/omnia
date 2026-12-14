"""The ``openrouter`` chain entry: a ``:free`` model through OpenRouter.

Quirks: the default free model takes no ``response_format``, so none is sent and the answer
may wrap its JSON in prose or a ``<think>`` block: the parser keeps the outermost JSON object.
OpenRouter asks callers to name themselves (``HTTP-Referer``, ``X-Title``). Free models name
severities freely (``important``, ``suggestion``, ``nitpick`` …), mapped here. Free models
set no per-minute token limit (only requests a minute and a day) but are slow on a long
prompt, so a request carries up to 60 000 tokens.

Pure apart from the HTTP its base makes: stdlib only.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, ClassVar

from review_gate.findings.parser import FindingParser, MalformedOutputError
from review_gate.sources.models.base import ModelSource
from review_gate.sources.registry import register


class OpenRouterParser(FindingParser):
    """A free model's answer: the JSON object inside whatever text surrounds it."""

    SEVERITIES: ClassVar[Mapping[str, str]] = {
        **FindingParser.SEVERITIES,
        "crit": "Critical",
        "blocker": "Critical",
        "high": "Major",
        "important": "Major",
        "error": "Major",
        "medium": "Minor",
        "moderate": "Minor",
        "warning": "Minor",
        "suggestion": "Minor",
        "low": "Trivial",
        "nit": "Trivial",
        "nitpick": "Trivial",
        "info": "Trivial",
        "style": "Trivial",
    }
    #: A leading reasoning block (only leading: the answer itself may quote such a tag).
    THINK = re.compile(r"^\s*<think>.*?</think>", re.DOTALL | re.IGNORECASE)

    def items(self, text: str) -> list[Any]:
        """The findings of the outermost JSON object, past any reasoning or prose."""
        text = self.THINK.sub("", text, count=1).strip()
        try:
            return super().items(text)
        except MalformedOutputError:
            start, end = text.find("{"), text.rfind("}")
            if start < 0 or end <= start:
                raise
            return super().items(text[start : end + 1])


@register
class OpenRouterSource(ModelSource):
    """A free model on OpenRouter."""

    NAME = "openrouter"
    LABEL = "OpenRouter"
    BASE_URL = "https://openrouter.ai/api/v1"
    DEFAULT_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
    KEY_VARIABLE = "OPENROUTER_API_KEY"
    CONTEXT_TOKENS = 60_000
    TIMEOUT = 240
    MAX_TOKENS = 8_192
    PARSER = OpenRouterParser

    def request(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        """No ``response_format``: the default free model rejects it."""
        body = super().request(messages)
        del body["response_format"]
        return body

    def headers(self) -> dict[str, str]:
        """OpenRouter's caller identification."""
        return {
            "HTTP-Referer": "https://github.com/osirisQdt2810/omnia",
            "X-Title": "Omnia review gate",
        }
