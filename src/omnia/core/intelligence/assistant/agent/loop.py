"""The agent loop: the model decides which tools to call, they run, it reads, it answers.

:class:`AgentLoop` is a standard ReAct tool-calling loop (ADR-070), generic over the tools and
the model:

1. The model is asked with the conversation and the tools it may call; it may write
   :meth:`~.policy.AgentPolicy.answer_tokens`, what the conversation leaves of the model's
   window (the policy's sizes fitted to that window first, :meth:`~.policy.AgentPolicy.within`;
   an unknown window is assumed to be 8,192 tokens).
2. When it asks for tools, each call is checked (:meth:`~.registry.ToolRegistry.check`) and run,
   in order; several in one turn are all answered. An unknown tool, unreadable or wrong
   arguments, a refused tool or one more than :attr:`~.policy.AgentPolicy.max_calls` is
   answered with an error observation, never an exception: the model may try again. A tool
   that raises is answered "failed" and logged.
3. Each observation is screened (the caller's ``screen``: text read from anywhere is data, and
   what reads as an instruction is withheld), cut to the policy's size, and sent back as a
   ``tool`` message — never as the rules or the question.
4. Repeat until the model answers without a tool. The last round the policy allows, a
   conversation estimated over its size, or a run past its time gets no tools, so the model must
   answer from what it has.
5. A request the server refuses as longer than its context (a small local server may hold 4,096
   tokens a request, whatever the policy assumed) is asked ONCE more, with every observation cut
   to :attr:`~.policy.AgentPolicy.shrunk_chars` and no tools: the model answers from the start
   of what it read rather than not at all.

The model is anything with ``stream_chat_with_tools`` (``LLMProvider``): its text streams out as
:class:`~.events.TextDelta` pieces. ``stop()`` is checked between pieces and between tools; once
it is True the model's stream is closed and :class:`AgentStoppedError` is raised.

Pure: no ``aqt``/``anki``; the model and the tools are injected.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Generator, Iterator, Sequence
from typing import Any, Optional, Protocol

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.agent.events import (
    AgentEvent,
    AgentOutcome,
    RoundEnded,
    TextDelta,
    ToolFinished,
    ToolStarted,
)
from omnia.core.intelligence.assistant.agent.policy import AgentPolicy
from omnia.core.intelligence.assistant.agent.registry import ToolRegistry
from omnia.core.intelligence.assistant.agent.tool import Tool, ToolResult
from omnia.core.intelligence.assistant.agent.tracing import AgentTrace, TraceStep
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.chat import (
    ChatMessage,
    ChatTurn,
    ToolCall,
    ToolSpec,
)
from omnia.core.intelligence.providers.llm.context_window import ContextWindow

logger = get_logger("agent")

#: Said at the end of an observation that had to be cut.
CUT_NOTE = "\n[cut: more was found than fits here]"
#: What a server says when a request is longer than its context (llama.cpp, vLLM, OpenAI).
_OVERFLOW = (
    "exceed_context",
    "context size",
    "context length",
    "maximum context",
    "too long",
)


class ChatModel(Protocol):
    """What the loop asks: a chat that may call tools, its text streamed (``LLMProvider``)."""

    def stream_chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[Any]:
        """Text pieces (``StreamChunk``), then one ``ChatTurn``."""
        ...


class AgentStoppedError(Exception):
    """The run was stopped (``stop()`` returned True)."""


class AgentLoop:
    """Runs one agent conversation (see the module docstring).

    Args:
        model: The chat model.
        registry: The tools it may call.
        policy: The run's limits (the defaults when None), fitted to ``window``.
        window: The model's context window (unknown when None: 8,192 tokens are assumed).
        clock: Seconds, monotonic (the time limit, the trace).
        estimate: How many tokens a text is, about (characters / 3.5 by default).
        screen: Applied to every observation before the model reads it (none by default).
    """

    def __init__(
        self,
        model: ChatModel,
        registry: ToolRegistry,
        policy: Optional[AgentPolicy] = None,
        *,
        window: Optional[ContextWindow] = None,
        clock: Callable[[], float] = time.monotonic,
        estimate: Optional[Callable[[str], int]] = None,
        screen: Optional[Callable[[str], str]] = None,
    ) -> None:
        self._model = model
        self._registry = registry
        self._window = window or ContextWindow()
        self._policy = (policy or AgentPolicy()).within(self._window)
        self._clock = clock
        self._estimate = estimate or (lambda text: int(len(text) / 3.5) + 1)
        self._screen = screen

    @property
    def policy(self) -> AgentPolicy:
        """The run's limits, fitted to the model's window."""
        return self._policy

    def run(
        self,
        messages: Sequence[ChatMessage],
        *,
        stop: Callable[[], bool] = lambda: False,
    ) -> Iterator[AgentEvent]:
        """Run the conversation that starts with ``messages`` (see the module docstring).

        Raises:
            AgentStoppedError: ``stop()`` became True.
            ProviderError: A model call failed (a tool's failure never raises).
        """
        transcript = list(messages)
        trace = AgentTrace()
        started = self._clock()
        offered = self._policy.offered(self._registry.names)
        for round_ in range(1, max(1, self._policy.max_rounds) + 1):
            closing = self._closing(round_, transcript, started)
            if closing:
                trace.stop_reason = closing
            specs = () if closing or not offered else self._registry.specs(offered)
            try:
                turn = yield from self._ask(round_, transcript, specs, stop, trace)
            except ProviderError as exc:
                if not self.overflowed(exc) or not self._shrink(transcript):
                    raise
                logger.info("agent: the request was over the server's context; shrunk")
                trace.stop_reason = "context"
                specs = ()
                turn = yield from self._ask(round_, transcript, specs, stop, trace)
            calls = turn.tool_calls if specs else ()
            if not calls:
                yield RoundEnded(round_, 0)
                yield AgentOutcome(turn.text, trace, tuple(transcript))
                return
            transcript.append(ChatMessage.assistant(turn.text, calls))
            yield from self._answer_calls(round_, calls, transcript, trace, stop)
            yield RoundEnded(round_, len(calls))
        # The last round offers no tool, so it always ends above; this is for max_rounds < 1.
        yield AgentOutcome("", trace, tuple(transcript))

    @staticmethod
    def overflowed(error: ProviderError) -> bool:
        """Whether ``error`` is a server refusing a request longer than its context."""
        said = str(error).lower()
        return error.status_code in (400, 413) and any(
            word in said for word in _OVERFLOW
        )

    def _shrink(self, transcript: list[ChatMessage]) -> bool:
        """Cut every observation to the policy's shrunk size; False when there was none."""
        limit = self._policy.shrunk_chars
        shrunk = False
        for index, message in enumerate(transcript):
            if message.role == "tool" and len(message.content) > limit:
                content = message.content[: limit - len(CUT_NOTE)] + CUT_NOTE
                transcript[index] = ChatMessage(
                    "tool", content, (), message.tool_call_id, message.name
                )
                shrunk = True
        return shrunk

    # --- one model call -------------------------------------------------------------------
    def _size(self, transcript: Sequence[ChatMessage]) -> int:
        """About how many tokens the conversation so far is."""
        return self._estimate("\n".join(message.content for message in transcript))

    def _closing(
        self, round_: int, transcript: Sequence[ChatMessage], started: float
    ) -> str:
        """Why this round is offered no tool (``""``: tools are offered)."""
        if round_ >= self._policy.max_rounds:
            return "rounds"
        if self._size(transcript) > self._policy.input_tokens:
            return "size"
        if self._clock() - started > self._policy.timeout_s:
            return "time"
        return ""

    def _ask(
        self,
        round_: int,
        transcript: Sequence[ChatMessage],
        specs: Sequence[ToolSpec],
        stop: Callable[[], bool],
        trace: AgentTrace,
    ) -> Generator[AgentEvent, None, ChatTurn]:
        """One model call; its text yielded as it comes. Returns its turn."""
        began = self._clock()
        turn: Optional[ChatTurn] = None
        stream = self._model.stream_chat_with_tools(
            list(transcript),
            list(specs),
            temperature=self._policy.temperature,
            max_tokens=self._policy.answer_tokens(self._size(transcript), self._window),
        )
        try:
            for item in stream:
                if stop():
                    raise AgentStoppedError()
                if isinstance(item, ChatTurn):
                    turn = item
                elif getattr(item, "text", ""):
                    yield TextDelta(item.text, round_)
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                close()
        trace.model_call(self._clock() - began, turn.usage if turn else None)
        return turn or ChatTurn()

    # --- the tools ------------------------------------------------------------------------
    def _answer_calls(
        self,
        round_: int,
        calls: Sequence[ToolCall],
        transcript: list[ChatMessage],
        trace: AgentTrace,
        stop: Callable[[], bool],
    ) -> Iterator[AgentEvent]:
        room = self._policy.round_chars
        for index, call in enumerate(calls):
            if stop():
                raise AgentStoppedError()
            began = self._clock()
            error = self._refusal(index, call)
            if error:
                result = ToolResult.failure(error)
            else:
                tool = self._registry.get(call.name)
                assert tool is not None  # checked by _refusal
                yield ToolStarted(round_, call, tool.label(call.arguments))
                result = self._run(tool, call)
            content, cut = self._observation(result, room)
            room -= len(content)
            transcript.append(ChatMessage.tool(call, content))
            step = TraceStep(
                round=round_,
                tool=call.name,
                arguments=dict(call.arguments),
                chars=len(content),
                seconds=self._clock() - began,
                error=result.content.removeprefix("ERROR: ") if result.error else "",
                truncated=result.truncated or cut,
                sources=result.sources,
            )
            trace.add(step)
            yield ToolFinished(round_, call, result, step)

    def _refusal(self, index: int, call: ToolCall) -> str:
        """Why ``call`` is not run (``""``: it is)."""
        if index >= self._policy.max_calls:
            return (
                f"at most {self._policy.max_calls} tool calls at once; "
                "ask again for the rest"
            )
        if call.name in self._registry and not self._policy.allows(call.name):
            return f"the tool {call.name!r} is not available now"
        return self._registry.check(call)

    @staticmethod
    def _run(tool: Tool, call: ToolCall) -> ToolResult:
        try:
            return tool.run(call.arguments)
        # Boundary: a tool that fails must cost its observation, never the whole run; the
        # model is told it failed and may answer from what else it has.
        except Exception:
            logger.exception("agent: the tool %s failed", call.name)
            return ToolResult.failure(f"{call.name} failed")

    def _observation(self, result: ToolResult, room: int) -> tuple[str, bool]:
        """What the model reads of ``result``: screened, and cut to the policy's sizes."""
        content = self._screen(result.content) if self._screen else result.content
        limit = max(200, min(self._policy.observation_chars, room))
        if len(content) <= limit:
            return content, False
        return self._cut(content, limit, result.tail), True

    @staticmethod
    def _cut(content: str, limit: int, tail: str) -> str:
        """``content`` kept to ``limit`` chars in all (with :data:`CUT_NOTE`).

        ``tail`` — ``content``'s own closing part (a tool's trailer line, e.g. naming the
        markers to cite) — is reserved first and never touched: cutting the *body* instead of
        slicing the whole string is what keeps it, whatever the body's size. A ``<source>``
        block (:mod:`..tools`'s own frame) whose close falls past the cut is
        dropped whole rather than left open.
        """
        tail = tail if tail and content.endswith(tail) else ""
        body = content[: len(content) - len(tail)] if tail else content
        body = body[: max(0, limit - len(CUT_NOTE) - len(tail))]
        opened, closed = body.rfind("<source"), body.rfind("</source>")
        if opened > closed:
            body = body[:opened].rstrip("\n")
        return body + CUT_NOTE + tail
