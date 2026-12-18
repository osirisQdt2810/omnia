"""A tool-calling model with no network, for the agent's scenario tests and its scripted eval.

:class:`ScriptedAgent` plays a careful model: in each round it calls the tools its plan names
(those it is offered), and once the plan is done it answers from what it was shown — for each
*truth* it must establish, the first line of a source that states it, cited by that source's
marker. So a scripted answer is exactly as grounded as its sources: if the tools did not bring
back what the question needs, the truth is missing from the answer and the evaluation says so.

Pure: no network, no Anki.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from typing import Any, Optional

from omnia.core.intelligence.providers.llm.chat import (
    ChatMessage,
    ChatTurn,
    ToolCall,
    ToolSpec,
)
from omnia.core.intelligence.providers.llm.provider import StreamChunk

#: A source block as the prompt and the tools write it.
_SOURCE = re.compile(r'<source id="(S\d+)"[^>]*>\n(.*?)\n</source>', re.S)


class ScriptedAgent:
    """Calls the planned tools, then answers with cited source lines (module docstring).

    Args:
        plan: Per round, the calls to make: ``(tool name, arguments)``.
        truths: What the answer must state, each found in a source line.
    """

    supports_tools = True
    name = "scripted"

    def __init__(
        self,
        plan: Sequence[Sequence[tuple[str, Mapping[str, Any]]]],
        truths: Sequence[str],
    ) -> None:
        self._plan = [list(calls) for calls in plan]
        self._truths = list(truths)
        self.asked: list[dict[str, Any]] = []

    def stream_chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[Any]:
        """The next planned calls, or the answer once the plan is done."""
        offered = {spec.name for spec in tools}
        self.asked.append({"messages": list(messages), "tools": sorted(offered)})
        if self._plan and offered:
            calls = tuple(
                ToolCall.parse(f"call_{len(self.asked)}_{i}", name, dict(arguments))
                for i, (name, arguments) in enumerate(self._plan.pop(0))
                if name in offered
            )
            if calls:
                yield ChatTurn("", calls, {"in": 0, "out": 0})
                return
        text = self.answer(messages)
        yield StreamChunk(text=text)
        yield ChatTurn(text, (), {"in": 0, "out": 0})

    def answer(self, messages: Sequence[ChatMessage]) -> str:
        """Each truth's first stating line, cited; ``NO_ANSWER`` when none is found."""
        blocks = _SOURCE.findall("\n".join(message.content for message in messages))
        paragraphs: list[str] = []
        for truth in self._truths:
            wanted = truth.casefold()
            for marker, body in blocks:
                line = next(
                    (ln for ln in body.splitlines() if wanted in ln.casefold()), None
                )
                if line:
                    paragraph = f"{line.strip()} [{marker}]"
                    if paragraph not in paragraphs:
                        paragraphs.append(paragraph)
                    break
        return "\n\n".join(paragraphs) or "NO_ANSWER"
