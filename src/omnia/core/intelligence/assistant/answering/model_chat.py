"""A chat of messages, no tools, asked of any LLM provider (:class:`ModelChat`).

The one-call answer and the search-query rewrite send the conversation the way the agent does:
the rules, the earlier turns as learner and Assistant messages, the new message. How it reaches
the provider:

* **a provider that can call tools** (``supports_tools``: every OpenAI-compatible endpoint,
  Gemini) is asked ``stream_chat_with_tools`` with no tool — a plain chat completion, which a
  server that refused tools (llama.cpp without ``--jinja``) still answers;
* **any other** is asked ``stream_text``: the system message as its system, the earlier turns as
  a ``<history>`` block, each turn's words neutralised like any data, before the last message.

Either way it yields ``StreamChunk`` text pieces, then the usage once when the provider reports
it. Closing the iterator (the learner's Stop) closes the provider's stream, on the thread that
iterates it.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Any, Optional

from omnia.core.intelligence.assistant.answering.prompting.source_ledger import data
from omnia.core.intelligence.providers.llm.chat import ChatMessage, ChatTurn
from omnia.core.intelligence.providers.llm.provider import PromptParts, StreamChunk

#: Who says an earlier message, in the ``<history>`` block of a provider without chat.
_SPEAKERS = {"user": "Learner", "assistant": "Assistant"}


class ModelChat:
    """Asks ``llm`` a chat (see the module docstring).

    Args:
        llm: The provider (an ``LLMProvider``, or anything with its streaming methods).
    """

    def __init__(self, llm: Any) -> None:
        self._llm = llm

    def stream(
        self,
        messages: Sequence[ChatMessage],
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[StreamChunk]:
        """The answer to ``messages`` (system first, the new message last), piece by piece.

        Raises:
            ProviderError: The call failed, before or mid-stream.
        """
        if getattr(self._llm, "supports_tools", False) is True:
            stream = self._llm.stream_chat_with_tools(
                list(messages), [], temperature=temperature, max_tokens=max_tokens
            )
        else:
            system, parts = self.flattened(messages)
            stream = self._llm.stream_text(
                parts, system=system, temperature=temperature, max_tokens=max_tokens
            )
        written = False
        try:
            for item in stream:
                if isinstance(item, ChatTurn):
                    # A provider that streamed nothing says it all in the turn.
                    if item.text and not written:
                        yield StreamChunk(text=item.text)
                    if item.usage:
                        yield StreamChunk(usage=item.usage)
                else:
                    written = written or bool(item.text)
                    yield item
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                close()

    @staticmethod
    def flattened(messages: Sequence[ChatMessage]) -> tuple[Optional[str], PromptParts]:
        """``messages`` as one prompt: the system message, and the earlier turns as a
        ``<history>`` block (the prefix) before the last message (the suffix)."""
        rest = list(messages)
        system = rest.pop(0).content if rest and rest[0].role == "system" else None
        last = rest.pop().content if rest else ""
        lines = [
            f"{_SPEAKERS.get(message.role, message.role)}: {data(message.content)}"
            for message in rest
        ]
        prefix = "<history>\n" + "\n".join(lines) + "\n</history>\n" if lines else ""
        return system, PromptParts(prefix=prefix, suffix=last)
