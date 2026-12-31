"""The translation out of what a model wrote around it (:class:`ReplyCleaner`)."""

from __future__ import annotations

import re

from omnia.core.intelligence.providers.translate.language_model.text_fence import (
    TextFence,
)

#: A reasoning model's thinking, before its answer (some servers drop the opening tag).
_THINKING = re.compile(r"\A(?:\s*<think>)?.*?</think>\s*", re.DOTALL)
#: Thinking that never ended: there is no answer after it.
_ONLY_THINKING = re.compile(r"\A\s*<think>.*\Z", re.DOTALL)
#: A code fence around the whole reply.
_CODE_FENCE = re.compile(r"\A```[^\n`]*\n(.*?)\n?```\Z", re.DOTALL)
#: What a model calls its answer: "Translation:", "**Vietnamese translation:**", "Bản dịch:".
_LABEL = re.compile(
    r"\A[\s*#]*(?:here(?:'s| is) (?:the|your) )?(?:\w+ )?(?:translation|bản dịch)"
    r"(?: (?:in|into|to) \w+)?\s*[:：]\**\s*",
    re.IGNORECASE,
)
#: A text that opens with a label of its own ("Note: …"): its translation may too.
_OWN_LABEL = re.compile(r"\A[^\n:：]{1,40}[:：]")
#: Quote marks, opening to closing.
_QUOTES = {
    '"': '"',
    "'": "'",
    "“": "”",
    "‘": "’",
    "«": "»",
    "„": "“",
    "「": "」",
    "『": "』",
}


class ReplyCleaner:
    """Takes off what a model adds to a translation, and only that.

    Each mark is left alone when the text translated has it too: a quoted sentence keeps its
    quotes, a code block its fence, "Note: …" its label.

    Args:
        original: The text that was translated.
    """

    def __init__(self, original: str) -> None:
        self._original = original.strip()

    def clean(self, reply: str) -> str:
        """The translation in ``reply``; ``""`` when there is none."""
        text = reply or ""
        if "<think>" not in self._original and "</think>" not in self._original:
            text = _ONLY_THINKING.sub("", _THINKING.sub("", text))
        # A model may repeat the markers it was given.
        text = TextFence.clean(text)
        if not self._original.startswith("```"):
            text = _CODE_FENCE.sub(r"\1", text).strip()
        if not _OWN_LABEL.match(self._original):
            text = _LABEL.sub("", text)
        return self._unquoted(text).strip()

    def _unquoted(self, text: str) -> str:
        """``text`` without quote marks around the whole of it that the original did not have."""
        closing = _QUOTES.get(text[:1])
        inside = text[1:-1]
        if (
            closing is None
            or len(text) < 2
            or not text.endswith(closing)
            or self._original[:1] in _QUOTES
            or text[0] in inside
            or closing in inside
        ):
            return text
        return inside
