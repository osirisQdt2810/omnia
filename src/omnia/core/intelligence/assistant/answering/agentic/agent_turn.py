"""The agent's answer: a small pack, then the model decides which read-only tools to call.

ADR-070. Inside the same guarded workflow as before — the scope and injection guard has already
let the question through, and the audit still runs last — the middle is a ReAct loop
(:class:`~omnia.core.intelligence.assistant.agent.AgentLoop`):

1. **A small pack** (:meth:`~..prompting.ContextBudget.agent`): the rules (with what each tool
   is for), the conversation's earlier turns as messages, then the facts, the guides the
   question's search query names (4 passages), the setup when shared, the question — and,
   last, to call the tools the question needs. No collection facts: shown them, a small model
   answered a question about one word from its deck's counts. The pack, the loop's sizes and
   every answer's ``max_tokens`` are fitted to the model's context window
   (``LLMProvider.context_window``; 8,192 tokens assumed when it is unknown); the earlier turns
   take their share of it (:meth:`~..prompting.ContextBudget.history_tokens`): on a small window
   the pack gives way to them, so the tools keep their rounds; a large one holds both
   (:meth:`~omnia.core.intelligence.assistant.agent.AgentPolicy.with_history`).
2. **The loop**: the model calls the tools the question needs (:class:`~...tools.AssistantToolbox`
   — read-only; which ones depends on what the learner lets it read), at most
   :attr:`~omnia.core.intelligence.assistant.agent.AgentPolicy.max_rounds` model calls, the last with no tool. Each tool
   runs on this worker thread; a collection read hops to Anki's collection thread and back. Each
   result is screened (:class:`~...tools.ObservationScreen`) and enters the question's
   :class:`~..prompting.SourceLedger`: the model cites it ``[S7]`` like the pack's sources.
3. **The answer streams** as a dimmed draft; a step line replaces the draft while a tool runs
   (:class:`~...reply.Step`). The model reads a follow-up with the conversation before it, and
   writes its own tool queries from it.
4. **The audit** checks every paragraph against what it cites — the pack's sources and every
   tool result alike — and nothing uncited survives. An answer with no marker at all (qwen3-4b
   sometimes forgets them after reading tool results) is sent back ONCE, with no tool, to be
   rewritten with its sources' markers; the rewrite is audited the same way.

**Fallback.** A provider that says it can call tools may still refuse them (a llama.cpp server
started without ``--jinja`` answers the first call with an error): when the first call fails
before any text or tool, the question is answered the one-call way instead, and a clear refusal
(400, 422, 501) is remembered, so the next question goes there at once. Not for ever: the
refusal expires after :attr:`AgentTurn.REFUSAL_TTL` seconds (5 minutes), or as soon as the
provider is built anew (the hub rebuilds it when its settings or endpoint change), and the
next question tries tools again (logged), so a server fixed meanwhile is used without
reopening the window.

Logs: the trace's summary (tools, argument NAMES, sizes, times), never an argument's value, a
result or the answer.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Callable, Generator, Iterator
from dataclasses import dataclass, replace
from time import monotonic
from typing import Any, ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.agent import (
    AgentLoop,
    AgentOutcome,
    AgentPolicy,
    AgentStoppedError,
    TextDelta,
    ToolStarted,
)
from omnia.core.intelligence.assistant.answering.answerer import AnswerTurn, TurnRequest
from omnia.core.intelligence.assistant.answering.draft_stream import DraftStream
from omnia.core.intelligence.assistant.answering.one_call import WorkflowTurn
from omnia.core.intelligence.assistant.answering.prompting import ContextBudget
from omnia.core.intelligence.assistant.model_chooser import ModelPick
from omnia.core.intelligence.assistant.reply import AnswerEvent, Begin, Chunk, Step
from omnia.core.intelligence.assistant.tools import AssistantToolbox, ObservationScreen
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.chat import ChatMessage, ChatTurn
from omnia.core.intelligence.providers.llm.context_window import ContextWindow
from omnia.core.language.i18n import Text

logger = get_logger("assistant")

#: The step line of a tool that says nothing itself.
_LOOKING = Text("Looking it up…", "Đang tra cứu…")
#: The step line while an answer is rewritten with its sources' markers.
_CITING = Text(
    "Matching the answer to its sources…", "Đang đối chiếu câu trả lời với nguồn…"
)
#: Asked of a model whose answer cited nothing (English: prompts are never translated).
_RECITE = (
    "Your answer cites no source. Write it again, in the same language, keeping only what "
    "the sources say, and end every paragraph with the markers of the sources it uses: "
    "[S1], [S2]... as given in the sources and tool results."
)
#: Added when the question lets the model's own knowledge in (ADR-146).
_RECITE_OWN = (
    " A paragraph from your own knowledge of the language or the card starts with [OWN] "
    "instead, and has no marker."
)


@dataclass(frozen=True)
class _Refusal:
    """A provider that refused tools: when, and the provider instance that did."""

    since: float
    llm: Any


class AgentTurn(AnswerTurn):
    """Answers with tools (see the module docstring).

    Args:
        toolbox: Builds a question's tools.
        workflow: Answers instead when the provider refuses tools.
        policy: The loop's limits (the defaults when None).
        screen: Screens each tool result (instruction-like lines withheld by default).
        **shared: What every way of answering takes (:class:`AnswerTurn`).
    """

    #: Statuses that say "this endpoint does not take tools": remembered for a while.
    REFUSALS: ClassVar[frozenset[int]] = frozenset({400, 422, 501})
    #: Seconds a refusal is remembered before tools are tried again.
    REFUSAL_TTL: ClassVar[float] = 300.0
    #: Statuses worth one try the one-call way, without remembering (a busy or odd server).
    RETRY_PLAIN: ClassVar[frozenset[int]] = frozenset({404, 500})

    def __init__(
        self,
        *,
        toolbox: AssistantToolbox,
        workflow: WorkflowTurn,
        policy: Optional[AgentPolicy] = None,
        screen: Optional[Callable[[str], str]] = None,
        **shared: Any,
    ) -> None:
        super().__init__(**shared)
        self._toolbox = toolbox
        self._workflow = workflow
        self._policy = policy or AgentPolicy()
        self._screen = screen or ObservationScreen()
        self._refusing: dict[str, _Refusal] = {}

    def accepts(self, pick: ModelPick, llm: Any) -> bool:
        """Whether to offer ``llm`` (``pick``'s provider) tools: no refusal remembered.

        A refusal is forgotten (and the re-probe logged) once :attr:`REFUSAL_TTL` has passed
        or when ``llm`` is not the instance that refused (its settings changed).
        """
        key = self._key(pick)
        refusal = self._refusing.get(key)
        if refusal is None:
            return True
        if llm is not refusal.llm:
            why = "its settings changed"
        elif monotonic() - refusal.since >= self.REFUSAL_TTL:
            why = f"{self.REFUSAL_TTL / 60:g} minutes passed"
        else:
            return False
        del self._refusing[key]
        logger.info(
            "assistant: trying tools with %s again (%s since it refused them)",
            pick.label or "the default provider",
            why,
        )
        return True

    def run(self, request: TurnRequest, llm: Any) -> Iterator[AnswerEvent]:
        """Pack, loop, audit (see the module docstring)."""
        reach = AssistantToolbox.reach(request.collection)
        window = self._window(llm)
        policy = self._policy.within(window)
        pack = ContextBudget.agent().within(window)
        # The earlier turns come out of the pack unless the window holds them beyond the
        # loop's own size: the tools' rounds keep their room either way.
        pack = replace(
            pack, room_tokens=pack.input_tokens + policy.history_room(window)
        )
        grounded = self._grounding.ground(
            request.text,
            query=request.query,
            verdict=request.verdict,
            history=request.history,
            setup=request.setup,
            live_facts=request.live_facts,
            collection=request.collection,
            language=request.language,
            canary=self._canary,
            budget=pack,
            tools=reach,
            card=request.card,
        )
        ledger = grounded.ledger
        registry = self._toolbox.registry(
            ledger,
            collection=request.collection,
            language=request.language,
        )
        prompt = grounded.prompt
        loop = AgentLoop(
            llm,
            registry,
            policy.with_history(prompt.history_tokens, window),
            window=window,
            estimate=ContextBudget.tokens,
            screen=self._screen,
        )
        logger.info(
            "assistant: asking %s (local=%s) as an agent with %s, %d earlier messages and "
            "tools %s, about %d tokens of %s",
            request.pick.label or "the default provider",
            request.pick.local,
            [slot.passage.id for slot in prompt.sources],
            len(prompt.history),
            list(registry.names),
            ContextBudget.tokens(prompt.text()),
            self._window_phrase(window),
        )
        yield Begin(
            tuple(ledger.allowed().values()),
            request.pick.label,
            request.pick.model,
            request.pick.local,
        )
        messages = prompt.messages()
        draft = DraftStream(self._parser)
        outcome: Optional[AgentOutcome] = None
        steps = 0
        try:
            for event in loop.run(messages, stop=request.stop):
                if isinstance(event, TextDelta):
                    shown = draft.feed(event.text)
                    if shown:
                        yield Chunk(shown)
                elif isinstance(event, ToolStarted):
                    steps += 1
                    draft.reset()
                    yield Step(
                        self._label(event.label),
                        tool=event.call.name,
                        citations=tuple(ledger.allowed().values()),
                    )
                elif isinstance(event, AgentOutcome):
                    outcome = event
        except ProviderError as exc:
            if (
                steps == 0
                and not draft.raw
                and self._falls_back(request.pick, llm, exc)
            ):
                yield from self._workflow.run(request, llm)
                return
            logger.warning("assistant: the model failed: %s", exc)
            yield self._offline(request, grounded, exc)
            return
        except AgentStoppedError:
            yield self._cancelled(request, grounded)
            return
        text = outcome.text if outcome is not None else ""
        if outcome is not None and self._uncited(text):
            try:
                draft.reset()
                yield Step(_CITING, tool="", citations=tuple(ledger.allowed().values()))
                text = yield from self._recite(
                    llm, outcome, text, draft, request, window
                )
            except (ProviderError, AgentStoppedError) as exc:
                # The first answer stands (the audit says what it lacks); a Stop ends here.
                logger.info("assistant: the rewrite with markers failed: %s", exc)
                if isinstance(exc, AgentStoppedError):
                    yield self._cancelled(request, grounded)
                    return
        trace = outcome.trace if outcome is not None else None
        if self._empty(text):
            logger.warning(
                "assistant: the model wrote no answer (%d chars, all thinking); %s",
                len(text),
                trace.summary() if trace is not None else "no trace",
            )
            yield self._wrote_nothing(request, grounded)
            return
        reply = self._audited(text, request, ledger, grounded)
        logger.info(
            "assistant: agent reply %s, %d chars (%d written), %d citations, trimmed=%s; %s",
            reply.kind.value,
            len(reply.markdown),
            len(text),
            len(reply.citations),
            reply.trimmed,
            trace.summary() if trace is not None else "no trace",
        )
        decks = tuple(c.ref.key for c in ledger.cited("deck") if c.ref.key)
        yield self._final(
            reply,
            request,
            grounded,
            usage=trace.usage if trace is not None else None,
            decks=decks,
            steps=len(trace.steps) if trace is not None else 0,
        )

    # --- an answer with no marker -------------------------------------------------------
    def _uncited(self, text: str) -> bool:
        """Whether ``text`` is an answer (not a sentinel) that cites nothing at all."""
        reply = self._parser.parse(text)
        return (
            bool(reply.paragraphs)
            and not reply.sentinel
            and not any(p.markers or p.general or p.own for p in reply.paragraphs)
        )

    def _recite(
        self,
        llm: Any,
        outcome: AgentOutcome,
        text: str,
        draft: DraftStream,
        request: TurnRequest,
        window: ContextWindow,
    ) -> Generator[AnswerEvent, None, str]:
        """Ask once more, with no tool, for the answer with its sources' markers."""
        messages = [
            *outcome.messages,
            ChatMessage.assistant(text),
            ChatMessage.user(
                _RECITE + (_RECITE_OWN if request.verdict.allows_own_knowledge else "")
            ),
        ]
        stream = llm.stream_chat_with_tools(
            messages,
            [],
            temperature=self._policy.temperature,
            max_tokens=self._policy.answer_tokens(
                ContextBudget.tokens("\n".join(m.content for m in messages)), window
            ),
        )
        rewritten = ""
        try:
            for item in stream:
                if request.stop():
                    raise AgentStoppedError()
                if isinstance(item, ChatTurn):
                    rewritten = item.text or rewritten
                elif getattr(item, "text", ""):
                    shown = draft.feed(item.text)
                    if shown:
                        yield Chunk(shown)
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                close()
        return rewritten or text

    # --- helpers ------------------------------------------------------------------------
    def _falls_back(self, pick: ModelPick, llm: Any, error: ProviderError) -> bool:
        """Whether a first call that failed means "no tools here" (and to answer plainly).

        A request over the server's context is not a refusal of tools: it is not remembered,
        and the one-call answer is not tried (its prompt is longer still).
        """
        if AgentLoop.overflowed(error):
            return False
        status = error.status_code
        if status in self.REFUSALS:
            self._refusing[self._key(pick)] = _Refusal(monotonic(), llm)
            logger.info(
                "assistant: %s refused tools (HTTP %s); answering in one call for %g minutes",
                pick.label or "the default provider",
                status,
                self.REFUSAL_TTL / 60,
            )
            return True
        if status in self.RETRY_PLAIN:
            logger.info(
                "assistant: %s failed with tools (HTTP %s); answering in one call",
                pick.label or "the default provider",
                status,
            )
            return True
        return False

    @staticmethod
    def _window_phrase(window: ContextWindow) -> str:
        """The window as the log line names it: "a window of 8192 tokens", or of unknown size."""
        if window.context_tokens:
            return f"a window of {window.context_tokens} tokens"
        return "a window of unknown size"

    @staticmethod
    def _key(pick: ModelPick) -> str:
        return f"{pick.provider or pick.label}|{pick.model}"

    @staticmethod
    def _label(label: Any) -> Text:
        """The step line: the tool's own pair (every Assistant tool has one)."""
        return label if isinstance(label, Text) else _LOOKING
