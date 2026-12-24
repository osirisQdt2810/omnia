"""One question's answer once a model is chosen: what it needs, and what every way of answering
shares (:class:`TurnRequest`, :class:`AnswerTurn`).

Two ways answer (ADR-070): :class:`~.one_call.WorkflowTurn`, one model call over passages
retrieved first (ADR-047…069), and :class:`~.agentic.AgentTurn`, a tool-calling agent over a
small pack. Both end the same way, here: the model's text parsed and audited against every source
it was shown, and one :class:`~..reply.Final` that names who answered and with what; a failed
model is ``OFFLINE``, a Stop is ``CANCELLED``. A model that wrote nothing, or only its thinking
(a ``<think>`` block cut at its budget, a reasoning stream that ended with no text), failed too
(ADR-081): it is ``OFFLINE`` with :data:`WROTE_NOTHING`, never "the guides don't say" — a model
with nothing to say writes ``NO_ANSWER``.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from typing import Any, Optional

from omnia.core.intelligence.assistant.answering.prompting import (
    ReplyParser,
    SetupSnapshot,
    SourceLedger,
    Turn,
)
from omnia.core.intelligence.assistant.collection import CollectionContext
from omnia.core.intelligence.assistant.grounding import Grounded, Grounding
from omnia.core.intelligence.assistant.guard import AnswerAuditor, ScopeVerdict
from omnia.core.intelligence.assistant.knowledge import (
    AnkiManualLinks,
    LiveFacts,
    Passage,
)
from omnia.core.intelligence.assistant.knowledge.knowledge_base import KnowledgeBase
from omnia.core.intelligence.assistant.model_chooser import ModelPick
from omnia.core.intelligence.assistant.reply import (
    AnswerEvent,
    AssistantReply,
    Final,
    ReplyKind,
)
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.context_window import ContextWindow
from omnia.core.language.i18n import Text, message_of

#: Sections offered when there is no answer.
SUGGESTIONS = 3
#: Why a model that wrote no answer failed (shown as the reply's detail).
WROTE_NOTHING = Text(
    "The model wrote no answer: it spent its whole reply thinking, or stopped early.",
    "Model không viết câu trả lời: nó dùng hết lượt trả lời để suy nghĩ, hoặc dừng sớm.",
)


@dataclass(frozen=True)
class TurnRequest:
    """Everything one answer needs once the guard let it through and a model was chosen.

    Attributes:
        text: The question, redacted: what is answered.
        verdict: The scope guard's verdict.
        pick: The model that answers.
        redacted: Something private-looking was taken out of the question.
        history: The conversation's earlier turns, oldest first.
        setup: The learner's setup, or None when not shared.
        live_facts: The live facts, or None when the setup is not shared.
        collection: The learner's collection, or None when not shared.
        language: The language the answer is written in: the question's (ADR-070).
        stop: True once the learner pressed Stop.
        query: What retrieval searches for: the question rewritten as a standalone search
            query after earlier turns (``""``: the question itself).
        directive: A follow-up directive's fixed instruction (ADR-137): ``text`` is then the
            previous question, answered again from its answer's sources (``""``: none).
        card: The note of the card on the learner's screen, when the question is about it
            (ADR-146; None: it is not, or none of its fields holds a word).
    """

    text: str
    verdict: ScopeVerdict
    pick: ModelPick
    redacted: bool = False
    history: Sequence[Turn] = ()
    setup: Optional[SetupSnapshot] = None
    live_facts: Optional[LiveFacts] = None
    collection: Optional[CollectionContext] = None
    language: str = "en"
    stop: Callable[[], bool] = lambda: False
    query: str = ""
    directive: str = ""
    card: Optional[Passage] = None


class AnswerTurn(ABC):
    """A way of answering (see the module docstring).

    Args:
        knowledge: The guides' and the code's indexes.
        grounding: What an answer is grounded in.
        parser: Reads the model's answer.
        auditor: Checks it.
        manual: Anki's manual pages.
        canary: The session's secret.
    """

    def __init__(
        self,
        *,
        knowledge: KnowledgeBase,
        grounding: Grounding,
        parser: ReplyParser,
        auditor: AnswerAuditor,
        manual: AnkiManualLinks,
        canary: str,
    ) -> None:
        self._knowledge = knowledge
        self._grounding = grounding
        self._parser = parser
        self._auditor = auditor
        self._manual = manual
        self._canary = canary

    @abstractmethod
    def run(self, request: TurnRequest, llm: Any) -> Iterator[AnswerEvent]:
        """Answer ``request`` with ``llm``: a ``Begin``, pieces, and one ``Final``, last.

        Raises nothing a provider raises: a failure is a ``Final`` that says so.
        """

    @staticmethod
    def _window(llm: Any) -> ContextWindow:
        """The answering model's context window; unknown when its provider cannot say.

        Read on this worker thread: a provider may ask its server (once per process).
        """
        read = getattr(llm, "context_window", None)
        window = read() if callable(read) else None
        return window if isinstance(window, ContextWindow) else ContextWindow()

    # --- the ending every way shares ------------------------------------------------------
    def _audited(
        self, raw: str, request: TurnRequest, ledger: SourceLedger, grounded: Grounded
    ) -> AssistantReply:
        """``raw`` parsed and audited against every source in ``ledger``."""
        return self._auditor.audit(
            self._parser.parse(raw),
            verdict=request.verdict,
            allowed=ledger.allowed(),
            support=ledger.support(),
            canary=self._canary,
            suggestions=grounded.suggestions[:SUGGESTIONS],
            links=self._manual.matches(self._knowledge.tokenizer.words(request.text)),
        )

    @staticmethod
    def _final(
        reply: AssistantReply,
        request: TurnRequest,
        grounded: Grounded,
        *,
        usage: Optional[dict[str, int]] = None,
        decks: tuple[str, ...] = (),
        steps: int = 0,
    ) -> Final:
        """``reply`` with who answered, the usage and what was read of the collection."""
        return Final(
            replace(
                reply,
                provider=request.pick.label,
                model=request.pick.model,
                usage=usage,
                redacted=request.redacted,
                collection=grounded.collection,
                collection_decks=tuple(dict.fromkeys((*grounded.decks, *decks))),
                steps=steps,
                redo_of=request.text if request.directive else "",
            )
        )

    @classmethod
    def _offline(
        cls, request: TurnRequest, grounded: Grounded, error: ProviderError
    ) -> Final:
        """The model could not be reached or failed: say so, with sections to read."""
        reply = AssistantReply(
            ReplyKind.OFFLINE,
            suggestions=grounded.suggestions[:SUGGESTIONS],
            detail=message_of(error),
        )
        return cls._final(reply, request, grounded)

    def _empty(self, raw: str) -> bool:
        """Whether the model wrote nothing an answer could be read from (its thinking aside)."""
        return not self._parser.visible(raw).strip()

    @classmethod
    def _wrote_nothing(cls, request: TurnRequest, grounded: Grounded) -> Final:
        """The model wrote no answer: a model failure (ADR-081), said so."""
        return cls._offline(request, grounded, ProviderError(WROTE_NOTHING))

    @classmethod
    def _cancelled(cls, request: TurnRequest, grounded: Grounded) -> Final:
        """The learner pressed Stop."""
        return cls._final(AssistantReply(ReplyKind.CANCELLED), request, grounded)
