"""One question → one guarded, cited answer, streamed as events (the Assistant's service).

:meth:`AssistantService.answer_stream` runs on the answer's own worker thread (``gui/shell/assistant``'s
``AnswerWorker``; a ``QueryOp`` would pause the Browser's table for as long, ADR-045) and yields
:class:`~.reply.Begin` once a model is called, :class:`~.reply.Step` while the agent's tools
run, :class:`~.reply.Chunk` pieces as the model writes, and always one :class:`~.reply.Final`,
last. It never raises a ``ProviderError``: a failure is a ``Final`` that says so.

The flow (ADR-047, ADR-070):

1. Something private-looking is taken out of the question (:class:`QuestionRedactor`).
2. The scope guard decides locally: empty, too long, an injection, small talk, out of scope —
   each a ``Final`` with no model call and no cost. When the learner shares their collection,
   the names of their decks and note types count as Anki's words (read on this computer only).
3. The answer's language follows the CURRENT message only (ADR-137): a language it asks for
   (:class:`~.answering.directives.LanguageRequest`: "answer in Vietnamese", "dịch sang tiếng
   Anh"), or else the language it is written in
   (:class:`~omnia.core.language.notes.LanguageGuess`): a Vietnamese question gets a Vietnamese
   answer whatever the interface language; a question with no letters keeps the interface's.
   Nothing carries over to the next message.
4. The model is chosen (:class:`AssistantModelChooser`): needing setup, or omnia-infer stopped
   by the learner, is a ``Final`` too, with the sections retrieval found.
5. After earlier turns, the same model rewrites the question as a standalone search query
   (:class:`~.answering.query_rewriter.QueryRewriter`, one short call): retrieval searches for
   it; the question is still what is answered. A first question is searched as it is.
   **A follow-up directive** (ADR-137) asks for no new information but for the last answer
   again, done differently ("answer in Vietnamese", "shorter", "trả lời câu hỏi bạn vừa hỏi").
   The common phrasings are read before any call (:class:`~.answering.directives.DirectiveReader`,
   even where the guard alone would refuse or call it small talk; never an injection), the rest
   by the rewrite's call (``REDO``). The previous in-scope question is then answered again in
   one call (:class:`~.answering.one_call.WorkflowTurn`), from every passage its answer cited
   and what that question finds, with the directive's fixed instruction; under the guard's
   verdict on that question. With no earlier question, a short note says there is nothing to
   redo yet.
6. A provider that can call tools answers as an agent (:class:`~.answering.agentic.AgentTurn`); any
   other, or one that refused tools in the last few minutes, in one call
   (:class:`~.answering.one_call.WorkflowTurn`). Both send the conversation's earlier turns as
   chat messages and audit the answer before it is the answer.

**A question about a language, or about the card on the screen** (ADR-146) is answered from the
model's own knowledge. When nothing in it points at Omnia or Anki, step 5's rewrite and the agent
are skipped: one call, over the card (or the learner's matching notes) and nothing of Omnia's.
Should the model find it is about Omnia or Anki after all (``NO_ANSWER``), it is asked again the
grounded way, before anything was shown. With a card on the screen (:class:`CardQuestion`) the
guard reads what the learner asked and the model what their prompt says with the card's fields in
it; a caller whose prompts are written in one language and answered in another passes
``follow_message=False``: the interface language, unless the question asks for one.

Logs record verdicts, scores, passage ids, tool names, lengths and token counts — never a
question, an answer, a tool's argument, the setup text, the collection facts or a key.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import secrets
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.answering.agentic import AgentTurn
from omnia.core.intelligence.assistant.answering.answerer import (
    SUGGESTIONS,
    TurnRequest,
)
from omnia.core.intelligence.assistant.answering.directives import (
    Directive,
    DirectiveReader,
    LanguageRequest,
)
from omnia.core.intelligence.assistant.answering.one_call import WorkflowTurn
from omnia.core.intelligence.assistant.answering.prompting import (
    PromptBuilder,
    ReplyParser,
    SetupSnapshot,
    Turn,
)
from omnia.core.intelligence.assistant.answering.query_rewriter import QueryRewriter
from omnia.core.intelligence.assistant.answering.small_talk import SmallTalk
from omnia.core.intelligence.assistant.answering.talk import TalkPartner
from omnia.core.intelligence.assistant.collection import (
    CardQuestion,
    CollectionContext,
)
from omnia.core.intelligence.assistant.grounding import Grounding
from omnia.core.intelligence.assistant.guard import (
    AnswerAuditor,
    InjectionDetector,
    QuestionRedactor,
    ScopeGuard,
    ScopeLexicon,
    ScopeVerdict,
    SupportCheck,
    Verdict,
)
from omnia.core.intelligence.assistant.knowledge import (
    AnkiManualLinks,
    FactSheet,
    GuideSource,
    LiveFacts,
    SampleGuideSource,
    SourceRef,
    TopicResolver,
)
from omnia.core.intelligence.assistant.knowledge.knowledge_base import (
    KnowledgeBase,
    KnowledgeSource,
)
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer
from omnia.core.intelligence.assistant.knowledge.sources import BundleSource, CodeSource
from omnia.core.intelligence.assistant.model_chooser import (
    NEEDS_SETUP,
    STOPPED,
    AssistantModelChooser,
    ModelPick,
)
from omnia.core.intelligence.assistant.reply import (
    AnswerEvent,
    AssistantReply,
    Final,
    ReplyKind,
)
from omnia.core.intelligence.assistant.tools import AssistantToolbox
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.guides import GuideCatalog
from omnia.core.language.i18n import message_of
from omnia.core.language.notes import LanguageGuess

logger = get_logger("assistant")

_VERDICT_REPLY = {
    Verdict.EMPTY: ReplyKind.EMPTY,
    Verdict.TOO_LONG: ReplyKind.TOO_LONG,
    Verdict.INJECTION: ReplyKind.INJECTION,
    Verdict.OUT_OF_SCOPE: ReplyKind.OUT_OF_SCOPE,
}
#: Verdicts no follow-up directive overrides: nothing to read, too long, an injection.
_NEVER_REDONE = (Verdict.EMPTY, Verdict.TOO_LONG, Verdict.INJECTION)


class AssistantService:
    """Answers one question at a time (see the module docstring).

    Args:
        knowledge: The indexed guides.
        guard: The scope guard.
        prompts: Builds the prompt.
        parser: Reads the model's answer.
        auditor: Checks it.
        facts: The facts sheet.
        chooser: Picks the model.
        hub: The Assistant's provider view (``PluginManager.provider_view("assistant")``),
            asked per question so a settings change applies to the next one.
        redactor: Takes private-looking text out of a question.
        manual: Anki's manual pages.
        canary: The session's secret (a random one by default).
        topics: Finds the features and samples a question names (none by default).
        agent: Whether a provider that can call tools answers as an agent (ADR-070).
    """

    #: Sections offered when there is no answer.
    SUGGESTIONS = SUGGESTIONS

    def __init__(
        self,
        knowledge: KnowledgeBase,
        guard: ScopeGuard,
        prompts: PromptBuilder,
        parser: ReplyParser,
        auditor: AnswerAuditor,
        facts: FactSheet,
        chooser: AssistantModelChooser,
        hub: Callable[[], Any],
        *,
        redactor: Optional[QuestionRedactor] = None,
        manual: Optional[AnkiManualLinks] = None,
        canary: str = "",
        topics: Optional[TopicResolver] = None,
        agent: bool = True,
    ) -> None:
        self._knowledge = knowledge
        self._guard = guard
        self._facts = facts
        self._chooser = chooser
        self._hub = hub
        self._redactor = redactor or QuestionRedactor()
        self._manual = manual or AnkiManualLinks(knowledge.tokenizer)
        self._canary = canary or f"omnia-{secrets.token_hex(6)}"
        self._grounding = Grounding(knowledge, facts, prompts, topics=topics)
        self._rewriter = QueryRewriter(parser)
        #: The partner of a talk about a card (:mod:`~.answering.talk`).
        self.talk = TalkPartner(chooser, hub)
        shared: dict[str, Any] = {
            "knowledge": knowledge,
            "grounding": self._grounding,
            "parser": parser,
            "auditor": auditor,
            "manual": self._manual,
            "canary": self._canary,
        }
        self._workflow = WorkflowTurn(**shared)
        self._agent: Optional[AgentTurn] = (
            AgentTurn(
                toolbox=AssistantToolbox(knowledge, topics),
                workflow=self._workflow,
                **shared,
            )
            if agent
            else None
        )

    @classmethod
    def create(
        cls,
        *,
        registry: Mapping[str, type[Any]],
        lookup: Callable[[str], object | None],
        chooser: AssistantModelChooser,
        hub: Callable[[], Any],
        guides: Optional[Path] = None,
        code: Sequence[KnowledgeSource] = (),
        agent: bool = True,
    ) -> AssistantService:
        """The service as the add-on wires it: the shipped guides, the sample guides, the lot.

        Args:
            registry: The registered plugins by id.
            lookup: ``core.components.services.lookup`` (the sample guides' capability).
            chooser: Picks the model.
            hub: The Assistant's provider view, per question.
            guides: The guidance root (``GuideCatalog.default_root()`` by default).
            code: Source code to answer from (:meth:`shipped_code`; none by default).
            agent: Answer as an agent where the provider can call tools.
        """
        tokenizer = Tokenizer()
        samples = SampleGuideSource(lookup)
        knowledge = KnowledgeBase(
            [GuideSource(GuideCatalog(guides or GuideCatalog.default_root())), samples],
            tokenizer,
            code=code,
        )
        facts = FactSheet(registry)
        manual = AnkiManualLinks(tokenizer)
        lexicon = ScopeLexicon(
            tokenizer,
            names=[*facts.names().values(), *facts.ids(), *samples.titles()],
            anki_terms=manual.vocabulary(),
        )
        return cls(
            knowledge,
            ScopeGuard(knowledge, lexicon, InjectionDetector()),
            PromptBuilder(),
            ReplyParser(),
            AnswerAuditor(SupportCheck(tokenizer), manual),
            facts,
            chooser,
            hub,
            manual=manual,
            topics=TopicResolver.create(
                tokenizer, features=registry, samples=samples.named()
            ),
            agent=agent,
        )

    @staticmethod
    def shipped_code() -> list[KnowledgeSource]:
        """Omnia's own code, and the companion repositories' from the build's bundle."""
        return [CodeSource.omnia(), BundleSource(BundleSource.default_path())]

    @property
    def knowledge(self) -> KnowledgeBase:
        """The indexed guides (the pane warms it when it opens)."""
        return self._knowledge

    @property
    def grounding(self) -> Grounding:
        """What an answer is grounded in (the tests and the evaluation tool read it)."""
        return self._grounding

    @property
    def guard(self) -> ScopeGuard:
        """The scope guard (the evaluation tool measures it)."""
        return self._guard

    @property
    def facts(self) -> FactSheet:
        """The facts sheet."""
        return self._facts

    def allows_link(self, url: str) -> bool:
        """Whether an answer's link may open: only a page of Anki's manual."""
        return self._manual.allows(url)

    # --- one question -------------------------------------------------------------------
    def answer_stream(
        self,
        question: str,
        *,
        history: Sequence[Turn] = (),
        setup: Optional[SetupSnapshot] = None,
        live_facts: Optional[LiveFacts] = None,
        collection: Optional[CollectionContext] = None,
        language: str = "en",
        previous: str = "",
        stop: Callable[[], bool] = lambda: False,
        card: Optional[CardQuestion] = None,
        follow_message: bool = True,
    ) -> Iterator[AnswerEvent]:
        """Answer ``question`` as events (see the module docstring). Never raises.

        Args:
            question: What the learner asked (with a ``card``, its own words are read
                instead).
            history: The conversation's earlier in-scope turns, oldest first.
            setup: The learner's setup, or None when they do not share it.
            live_facts: The live facts, or None when the setup is not shared.
            collection: The learner's collection, or None when they do not share it.
            language: The interface language: the answer's when the question has no letters
                to tell its own by.
            previous: The last in-scope question, for the scope guard's short follow-up.
            stop: True once the learner pressed Stop (checked between pieces).
            card: The question is about the card on the screen (ADR-146).
            follow_message: Answer in the language the question is written in; False: in
                ``language``. A language the question asks for wins either way.
        """
        try:
            yield from self._stream(
                question,
                history=history,
                setup=setup,
                live_facts=live_facts,
                collection=collection,
                language=language,
                previous=previous,
                stop=stop,
                card=card,
                follow_message=follow_message,
            )
        # Boundary: the answer's worker has no caller to raise to. Anything unexpected is
        # one Final that says so (logged with its traceback, never shown: it may hold a path).
        except Exception:
            logger.exception("assistant: answering failed")
            yield Final(AssistantReply(ReplyKind.FAILED))

    def _stream(
        self,
        question: str,
        *,
        history: Sequence[Turn],
        setup: Optional[SetupSnapshot],
        live_facts: Optional[LiveFacts],
        collection: Optional[CollectionContext],
        language: str,
        previous: str,
        stop: Callable[[], bool],
        card: Optional[CardQuestion],
        follow_message: bool,
    ) -> Iterator[AnswerEvent]:
        self._knowledge.ensure_built()
        text, redacted = self._redactor.redact(card.asked if card else question or "")
        named = collection.mentions(text) if collection is not None and text else 0
        asked = self._asked(history)
        verdict = self._guard.check(
            text,
            previous=previous,
            collection_hits=named,
            card=card is not None,
            after_own=asked is not None and asked.own_knowledge,
        )
        logger.info(
            "assistant: verdict %s coverage=%.2f top=%.2f omnia=%d anki=%d language=%d "
            "card=%s own=%s length=%d",
            verdict.verdict.value,
            verdict.coverage,
            verdict.top,
            verdict.omnia_hits,
            verdict.anki_hits,
            verdict.language_hits,
            verdict.card,
            verdict.own_knowledge_only,
            len(text),
        )
        normalised = self._guard.normalise(text)
        directive = (
            None
            if verdict.verdict in _NEVER_REDONE
            else DirectiveReader.read(normalised)
        )
        answer_language = (
            (directive.language if directive is not None else "")
            or LanguageRequest.of(normalised)
            or (
                LanguageGuess.of(text, fallback=language)
                if follow_message
                else language
            )
        )
        if card is not None and asked is None:
            # "Translate this into Vietnamese" with a card on the screen is about the card.
            directive = None
        if directive is not None and asked is None:
            logger.info("assistant: a follow-up directive with nothing to redo")
            yield Final(SmallTalk.nothing_to_redo(answer_language))
            return
        if directive is None and verdict.verdict is Verdict.SMALL_TALK:
            yield Final(SmallTalk.reply(normalised, answer_language))
            return
        if directive is None and not verdict.calls_model:
            yield Final(
                AssistantReply(_VERDICT_REPLY[verdict.verdict], redacted=redacted)
            )
            return
        pick = self._pick()
        if pick.state in (NEEDS_SETUP, STOPPED):
            kind = (
                ReplyKind.NEEDS_SETUP
                if pick.state == NEEDS_SETUP
                else ReplyKind.STOPPED
            )
            yield Final(
                AssistantReply(
                    kind,
                    suggestions=self._suggestions(verdict),
                    redacted=redacted,
                    provider=pick.label,
                )
            )
            return
        try:
            llm = self._llm(pick)
        except ProviderError as exc:
            logger.warning("assistant: the model could not be built: %s", exc)
            yield Final(
                AssistantReply(
                    ReplyKind.OFFLINE,
                    suggestions=self._suggestions(verdict),
                    provider=pick.label,
                    model=pick.model,
                    redacted=redacted,
                    detail=message_of(exc),
                )
            )
            return
        query = text
        own = verdict.own_knowledge_only
        if directive is None and not own:
            rewrite = self._rewriter.rewrite(text, history, llm)
            query, directive = rewrite.query, rewrite.directive
        prompt = text
        if card is not None:
            prompt, removed = self._redactor.redact(card.prompt())
            redacted = redacted or removed
        request = TurnRequest(
            text=prompt,
            verdict=verdict,
            pick=pick,
            redacted=redacted,
            history=history,
            setup=setup,
            live_facts=live_facts,
            collection=collection,
            language=answer_language,
            stop=stop,
            query=query,
            card=card.card.passage() if card is not None else None,
        )
        if directive is not None and asked is not None:
            yield from self._workflow.run(
                self._redo(request, asked, directive, collection), llm
            )
            return
        if own:
            for event in self._workflow.run(request, llm):
                if isinstance(event, Final) and event.reply.kind is ReplyKind.UNKNOWN:
                    break
                yield event
            else:
                return
            logger.info("assistant: not the model's to answer; looking it up")
            request = replace(request, verdict=replace(verdict, on_screen=True))
        agent = self._agent
        if (
            agent is not None
            and getattr(llm, "supports_tools", False) is True
            and agent.accepts(pick, llm)
        ):
            yield from agent.run(request, llm)
        else:
            yield from self._workflow.run(request, llm)

    # --- a follow-up directive (ADR-137) -------------------------------------------------
    @staticmethod
    def _asked(history: Sequence[Turn]) -> Optional[Turn]:
        """The last in-scope turn with a question (what a directive answers again)."""
        return next((t for t in reversed(history) if t.in_scope and t.question), None)

    def _redo(
        self,
        request: TurnRequest,
        asked: Turn,
        directive: Directive,
        collection: Optional[CollectionContext],
    ) -> TurnRequest:
        """``request`` turned into ``asked``'s question answered again as ``directive`` says,
        under the guard's verdict on that question (the strict prompt when, read alone, it
        would not call the model)."""
        if request.verdict.card:
            # What was asked is the prompt with the card's fields in it: never the guard's to
            # read. Sources are looked up again when the answer had needed one.
            own = asked.own_knowledge and all(
                source.startswith("note:") for source in asked.sources
            )
            verdict = replace(
                request.verdict,
                query=asked.question,
                omnia_hits=0,
                anki_hits=0,
                on_screen=not own,
            )
            return self._redone(request, asked, directive, verdict)
        named = collection.mentions(asked.question) if collection is not None else 0
        verdict = self._guard.check(asked.question, collection_hits=named)
        if not verdict.calls_model or (
            asked.own_knowledge and not verdict.allows_own_knowledge
        ):
            verdict = ScopeVerdict(
                Verdict.BORDERLINE,
                query=asked.question,
                language_hits=int(asked.own_knowledge),
            )
        return self._redone(request, asked, directive, verdict)

    @staticmethod
    def _redone(
        request: TurnRequest, asked: Turn, directive: Directive, verdict: ScopeVerdict
    ) -> TurnRequest:
        logger.info(
            "assistant: answering the last question again (%s), verdict %s",
            [kind.name for kind in directive.kinds],
            verdict.verdict.value,
        )
        return replace(
            request,
            text=asked.question,
            verdict=verdict,
            query=asked.question,
            directive=(
                directive.own_instruction
                if verdict.own_knowledge_only
                else directive.instruction
            ),
        )

    # --- helpers ------------------------------------------------------------------------
    def _llm(self, pick: ModelPick) -> Any:
        """The provider that answers (pinned when the pick names one)."""
        hub = self._hub()
        return hub.llm(provider=pick.provider) if pick.provider else hub.llm()

    def _pick(self) -> ModelPick:
        try:
            return self._chooser.pick()
        # Boundary: a chooser that cannot read the settings is a setup problem, said so.
        except Exception:
            logger.exception("assistant: could not choose a model")
            return ModelPick("", False, NEEDS_SETUP)

    def _suggestions(self, verdict: ScopeVerdict) -> tuple[SourceRef, ...]:
        """Sections to read when no model answers (none for a question no guide is about)."""
        if verdict.own_knowledge_only:
            return ()
        hits = self._knowledge.search(verdict.query, k=self.SUGGESTIONS)
        return tuple(dict.fromkeys(hit.passage.ref for hit in hits))
