"""The one-call answer: passages retrieved first, one streamed model call, the audit (ADR-047).

The way every model answered before ADR-070, and the way a provider that cannot call tools
still does: the guides, the code, the learner's templates and notes are picked by relevance to
the question's search query (:class:`~...grounding.Grounding`, ADR-069), the prompt is built
within the one budget (ADR-058; a smaller pack and a longer answer when the whole answer is the
model's own knowledge, ADR-146), and the answer streams (ADR-050) through a
:class:`~..draft_stream.DraftStream`. The model is sent the conversation as a chat: the rules,
the earlier turns as messages, then the question with its sources (:class:`~..model_chat.ModelChat`).

The learner's Stop is a flag the stream checks between pieces: the generator is closed HERE, on
the thread that iterates it (closing it from the UI thread raises ``ValueError`` while it runs).
No other provider call is made while the stream is open: the stream holds the HTTP layer's
permit, and a second call would wait for it for ever on a capacity of one.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.answering.answerer import AnswerTurn, TurnRequest
from omnia.core.intelligence.assistant.answering.draft_stream import DraftStream
from omnia.core.intelligence.assistant.answering.model_chat import ModelChat
from omnia.core.intelligence.assistant.answering.prompting import (
    AssistantPrompt,
    ContextBudget,
)
from omnia.core.intelligence.assistant.reply import AnswerEvent, Begin, Chunk
from omnia.core.intelligence.providers.errors import ProviderError

logger = get_logger("assistant")


class WorkflowTurn(AnswerTurn):
    """Answers in one model call (see the module docstring)."""

    def run(self, request: TurnRequest, llm: Any) -> Iterator[AnswerEvent]:
        """Ground, stream, audit."""
        own = request.verdict.own_knowledge_only
        budget = (ContextBudget.own_knowledge() if own else ContextBudget()).within(
            self._window(llm)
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
            budget=budget,
            directive=request.directive,
            card=request.card,
        )
        prompt = grounded.prompt
        logger.info(
            "assistant: asking %s (local=%s) in one call with %s (named %s), %d earlier "
            "messages, about %d tokens",
            request.pick.label or "the default provider",
            request.pick.local,
            [slot.passage.id for slot in prompt.sources],
            [*grounded.named.guides, *grounded.named.code],
            len(prompt.history),
            ContextBudget.tokens(prompt.text()),
        )
        yield Begin(
            tuple(grounded.allowed.values()),
            request.pick.label,
            request.pick.model,
            request.pick.local,
        )
        draft = DraftStream(self._parser)
        usage: Optional[dict[str, int]] = None
        try:
            for piece, piece_usage in self._stream(llm, prompt, budget, request):
                usage = piece_usage or usage
                shown = draft.feed(piece)
                if shown:
                    yield Chunk(shown)
        except ProviderError as exc:
            logger.warning("assistant: the model failed: %s", exc)
            yield self._offline(request, grounded, exc)
            return
        except _StoppedError:
            yield self._cancelled(request, grounded)
            return
        if self._empty(draft.raw):
            logger.warning(
                "assistant: the model wrote no answer (%d chars, all thinking), usage=%s",
                len(draft.raw),
                usage,
            )
            yield self._wrote_nothing(request, grounded)
            return
        reply = self._audited(draft.raw, request, grounded.ledger, grounded)
        logger.info(
            "assistant: reply %s, %d chars (%d written), %d citations, trimmed=%s, "
            "usage=%s",
            reply.kind.value,
            len(reply.markdown),
            len(draft.raw),
            len(reply.citations),
            reply.trimmed,
            usage,
        )
        yield self._final(reply, request, grounded, usage=usage)

    @staticmethod
    def _stream(
        llm: Any, prompt: AssistantPrompt, budget: ContextBudget, request: TurnRequest
    ) -> Iterator[tuple[str, Optional[dict[str, int]]]]:
        """``(text, usage)`` pieces of the model's stream, closed here on Stop.

        Raises:
            ProviderError: The call failed, before or mid-stream.
            _StoppedError: The learner pressed Stop (the stream is closed first).
        """
        stream = ModelChat(llm).stream(
            prompt.messages(),
            temperature=budget.temperature,
            max_tokens=budget.max_tokens,
        )
        try:
            for piece in stream:
                if request.stop():
                    raise _StoppedError()
                yield piece.text, piece.usage
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                close()


class _StoppedError(Exception):
    """The learner pressed Stop while the answer streamed."""
