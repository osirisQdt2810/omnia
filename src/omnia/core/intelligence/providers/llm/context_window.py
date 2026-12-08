"""How many tokens one request to a model may hold (:class:`ContextWindow`).

Servers check a request against the model's window in one of two ways: vLLM, llama.cpp and
OpenAI refuse a request whose ``prompt + max_tokens`` is over it; Gemini caps the output
(``outputTokenLimit``) and the input separately. So a caller sizing ``max_tokens`` needs both
numbers, and needs to know when neither is known: then it keeps the assumption it made before
windows were read (8,192 tokens, the smallest omnia-infer serves; ADR-081).

A provider reads its model's window (``LLMProvider.context_window``): from the server where it
says (omnia-infer's and vLLM's ``GET /models``, llama.cpp's ``GET /props``, OpenRouter's
listing, Gemini's ``GET models/{model}``), else from :meth:`ContextWindow.published`, the windows the
hosted vendors publish for their model families.

Pure: stdlib only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, ClassVar

#: Model-id prefix -> (context, max output) as the vendor publishes it, read only when the
#: server says nothing itself. Conservative: where a family's members differ, the smallest.
#: The longest matching prefix wins (``gemini-2.0`` over ``gemini-``).
_PUBLISHED: dict[str, tuple[int, int]] = {
    "gpt-5": (400_000, 128_000),
    "gpt-4.1": (1_047_576, 32_768),
    "gpt-4o": (128_000, 16_384),
    "gpt-4-turbo": (128_000, 4_096),
    "gpt-3.5-turbo": (16_385, 4_096),
    "o1": (200_000, 100_000),
    "o1-mini": (128_000, 65_536),
    "o1-preview": (128_000, 32_768),
    "o3": (200_000, 100_000),
    "o4-mini": (200_000, 100_000),
    "gemini-": (1_048_576, 65_536),
    "gemini-2.0": (1_048_576, 8_192),
    "gemini-1.5": (1_048_576, 8_192),
}


@dataclass(frozen=True)
class ContextWindow:
    """A model's window: the tokens one request may hold, and the most it may write.

    Attributes:
        context_tokens: Prompt and output together, in one request; 0 when unknown.
        max_output_tokens: The most one request may generate; 0 when the server sets no
            limit beyond ``context_tokens`` (or it is unknown).
    """

    context_tokens: int = 0
    max_output_tokens: int = 0

    #: The most a larger window multiplies a budget sized for the assumed one (:meth:`scale`).
    #: Past it a longer prompt buys little (the number and size of passages, not the room,
    #: limit a pack) and costs every call its time and money.
    MAX_GROWTH: ClassVar[float] = 2.0

    @property
    def known(self) -> bool:
        """Whether the window's size is known."""
        return self.context_tokens > 0

    @classmethod
    def of(cls, context: Any, output: Any = 0) -> ContextWindow:
        """A window from two numbers read off a server's JSON: anything but a positive
        number (``None``, a string, ``true``) reads as 0, unknown."""
        return cls(_positive(context), _positive(output))

    @classmethod
    def published(cls, model: str) -> ContextWindow:
        """The window the vendor publishes for ``model``'s family; unknown when not listed.

        Matched on the id after its last ``/``, so OpenRouter's ``openai/gpt-4o`` reads as
        ``gpt-4o``.
        """
        name = model.rpartition("/")[2].strip().lower()
        matches = [prefix for prefix in _PUBLISHED if name.startswith(prefix)]
        if not matches:
            return cls()
        return cls(*_PUBLISHED[max(matches, key=len)])

    def scale(self, assumed: int, reserve: int) -> float:
        """What a budget sized for an ``assumed``-token window is multiplied by to fit this one.

        Both windows are taken less ``reserve`` (kept free for the tools' schemas and the
        estimate's error, whatever the window), so a 4,096-token window gets 0.43 of what
        8,192 does, not half: half would leave the answer less than its floor. 1.0 when this
        window is unknown; never more than :attr:`MAX_GROWTH`.
        """
        if not self.known or assumed <= reserve:
            return 1.0
        room = max(0, self.context_tokens - reserve)
        return min(self.MAX_GROWTH, room / (assumed - reserve))


def _positive(value: Any) -> int:
    """``value`` as a positive int, else 0 (a bool is not a number here)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    return int(value) if value > 0 else 0
