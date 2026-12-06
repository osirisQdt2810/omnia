"""One question → one guarded, cited answer, streamed as events (the Assistant's service).

:meth:`AssistantService.answer_stream` runs on the answer's own worker thread (``gui/assistant``'s
``AnswerWorker``; a ``QueryOp`` would pause the Browser's table for as long, ADR-045) and yields
:class:`~.reply.Begin` once a model is called, :class:`~.reply.Chunk` pieces as it writes, and
always one :class:`~.reply.Final`, last. It never raises a ``ProviderError``: a failure is a
``Final`` that says so.

The flow (ADR-047):

1. Something private-looking is taken out of the question (:class:`QuestionRedactor`).
2. The scope guard decides locally: empty, too long, an injection, out of scope — each a
   ``Final`` with no model call and no cost. When the learner shares their collection, the
   names of their decks and note types count as Anki's words (read on this computer only).
3. The model is chosen (:class:`AssistantModelChooser`): needing setup, or omnia-infer stopped by
   the learner, is a ``Final`` too, with the sections retrieval found.
4. One budget for every model (ADR-058); the passages are retrieved, the collection facts the
   question needs are read (:class:`~.collection.CollectionContext`, when shared), and the prompt
   built (facts, sources, collection, setup, history, question).
5. The answer streams. The first :data:`HOLD_CHARS` characters are held back, so a refusal
   sentinel never flashes on screen, and a reasoning model's scratchpad is never shown. The
   learner's Stop is a flag the stream checks between pieces: the generator is closed HERE, on
   the thread that iterates it (closing it from the UI thread raises ``ValueError`` while it
   runs). No other provider call is made while the stream is open: the stream holds the HTTP
   layer's permit, and a second call would wait for it for ever on a capacity of one.
6. When the stream ends the answer is parsed and audited (:class:`AnswerAuditor`); the ``Final``
   replaces what was streamed. Usage is recorded once, by the hub's recording wrapper.

Logs record verdicts, scores, passage ids, lengths and token counts — never a question, an
answer, the setup text, the collection facts or a key.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import secrets
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, ClassVar, Optional

from omnia.core.assistant.collection import CollectionContext, CollectionSnapshot
from omnia.core.assistant.guard import (
    AnswerAuditor,
    InjectionDetector,
    QuestionRedactor,
    ScopeGuard,
    ScopeLexicon,
    ScopeVerdict,
    SupportCheck,
    Verdict,
)
from omnia.core.assistant.knowledge import (
    AnkiManualLinks,
    FactSheet,
    GuideSource,
    LiveFacts,
    SampleGuideSource,
    SourceRef,
    TopicResolver,
    Topics,
)
from omnia.core.assistant.knowledge_base import KnowledgeBase
from omnia.core.assistant.model_chooser import (
    NEEDS_SETUP,
    STOPPED,
    AssistantModelChooser,
    ModelPick,
)
from omnia.core.assistant.prompting import (
    ContextBudget,
    PromptBuilder,
    ReplyParser,
    SetupSnapshot,
    Turn,
)
from omnia.core.assistant.reply import (
    AnswerEvent,
    AssistantReply,
    Begin,
    Chunk,
    Citation,
    Final,
    ReplyKind,
)
from omnia.core.assistant.retrieval import Hit, Tokenizer
from omnia.core.guides import GuideCatalog
from omnia.core.i18n import message_of
from omnia.core.logging import get_logger
from omnia.core.providers.errors import ProviderError

logger = get_logger("assistant")

#: The facts sheet, as a source the model cites ``[F]``.
FACTS_REF = SourceRef(
    kind="facts",
    key="",
    path="",
    section=0,
    title="Omnia's features",
    doc_title="Omnia",
)
#: The learner's collection, as a source the model cites ``[C]`` (ADR-058).
COLLECTION_REF = SourceRef(
    kind="collection",
    key="",
    path="",
    section=0,
    title="Your collection",
    doc_title="Your collection",
)
_VERDICT_REPLY = {
    Verdict.EMPTY: ReplyKind.EMPTY,
    Verdict.TOO_LONG: ReplyKind.TOO_LONG,
    Verdict.INJECTION: ReplyKind.INJECTION,
    Verdict.OUT_OF_SCOPE: ReplyKind.OUT_OF_SCOPE,
}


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
    """

    #: Characters held back at the start of a stream (a sentinel is at most 12).
    HOLD_CHARS: ClassVar[int] = 16
    #: Sections offered when there is no answer.
    SUGGESTIONS: ClassVar[int] = 3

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
    ) -> None:
        self._knowledge = knowledge
        self._guard = guard
        self._prompts = prompts
        self._parser = parser
        self._auditor = auditor
        self._facts = facts
        self._chooser = chooser
        self._hub = hub
        self._redactor = redactor or QuestionRedactor()
        self._manual = manual or AnkiManualLinks(knowledge.tokenizer)
        self._canary = canary or f"omnia-{secrets.token_hex(6)}"
        self._topics = topics

    @classmethod
    def create(
        cls,
        *,
        registry: Mapping[str, type[Any]],
        lookup: Callable[[str], object | None],
        chooser: AssistantModelChooser,
        hub: Callable[[], Any],
        guides: Optional[Path] = None,
    ) -> AssistantService:
        """The service as the add-on wires it: the shipped guides, the sample guides, the lot.

        Args:
            registry: The registered plugins by id.
            lookup: ``core.services.lookup`` (the sample guides' capability).
            chooser: Picks the model.
            hub: The Assistant's provider view, per question.
            guides: The guidance root (``GuideCatalog.default_root()`` by default).
        """
        tokenizer = Tokenizer()
        samples = SampleGuideSource(lookup)
        knowledge = KnowledgeBase(
            [GuideSource(GuideCatalog(guides or GuideCatalog.default_root())), samples],
            tokenizer,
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
        )

    @property
    def knowledge(self) -> KnowledgeBase:
        """The indexed guides (the pane warms it when it opens)."""
        return self._knowledge

    @property
    def guard(self) -> ScopeGuard:
        """The scope guard (the evaluation tool measures it)."""
        return self._guard

    @property
    def facts(self) -> FactSheet:
        """The facts sheet (the pane's "What is sent" shows its live part)."""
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
    ) -> Iterator[AnswerEvent]:
        """Answer ``question`` as events (see the module docstring). Never raises.

        Args:
            question: What the learner asked.
            history: The thread's last in-scope turns, oldest first.
            setup: The learner's setup, or None when they do not share it.
            live_facts: The live facts, or None when the setup is not shared.
            collection: The learner's collection, or None when they do not share it.
            language: The UI language the answer is asked in.
            previous: The last in-scope question, for a short follow-up.
            stop: True once the learner pressed Stop (checked between pieces).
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
    ) -> Iterator[AnswerEvent]:
        self._knowledge.ensure_built()
        text, redacted = self._redactor.redact(question or "")
        named = collection.mentions(text) if collection is not None and text else 0
        verdict = self._guard.check(text, previous=previous, collection_hits=named)
        logger.info(
            "assistant: verdict %s coverage=%.2f top=%.2f omnia=%d anki=%d length=%d",
            verdict.verdict.value,
            verdict.coverage,
            verdict.top,
            verdict.omnia_hits,
            verdict.anki_hits,
            len(text),
        )
        if not verdict.calls_model:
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
        yield from self._answer(
            text,
            verdict=verdict,
            pick=pick,
            redacted=redacted,
            history=history,
            setup=setup,
            live_facts=live_facts,
            collection=collection,
            language=language,
            stop=stop,
        )

    def _answer(
        self,
        text: str,
        *,
        verdict: ScopeVerdict,
        pick: ModelPick,
        redacted: bool,
        history: Sequence[Turn],
        setup: Optional[SetupSnapshot],
        live_facts: Optional[LiveFacts],
        collection: Optional[CollectionContext],
        language: str,
        stop: Callable[[], bool],
    ) -> Iterator[AnswerEvent]:
        budget = ContextBudget()
        named = self._topics.named(verdict.query) if self._topics else Topics()
        hits = self._knowledge.pick(
            verdict.query, k=budget.passages, named=named.guides, language=language
        )
        snapshot = self._snapshot(collection, text, budget)
        sent = snapshot.text() if snapshot is not None else ""
        only = self._relevant(hits, verdict.query) | self._acting(snapshot)
        facts = self._facts.text(live=live_facts, only=only)
        setup_text = self._setup_text(setup, only)
        prompt = self._prompts.build(
            text,
            hits=hits,
            facts=facts,
            setup=setup_text,
            history=history,
            language=language,
            general_anki=verdict.allows_general_anki,
            budget=budget,
            canary=self._canary,
            collection=sent,
        )
        allowed = {
            slot.marker: Citation(slot.marker, slot.passage.ref, slot.passage.language)
            for slot in prompt.sources
        }
        allowed["F"] = Citation("F", FACTS_REF, "en")
        support = {
            slot.marker: [p.text for p in self._knowledge.section(slot.passage.ref)]
            or [slot.passage.text]
            for slot in prompt.sources
        }
        support["F"] = [facts]
        if sent:
            allowed["C"] = Citation("C", COLLECTION_REF, "en")
            support["C"] = [sent]
        decks = snapshot.deck_names() if snapshot is not None else ()
        logger.info(
            "assistant: asking %s (local=%s) with %s (named %s), about %d tokens",
            pick.label or "the default provider",
            pick.local,
            [slot.passage.id for slot in prompt.sources],
            list(named.guides),
            ContextBudget.tokens(prompt.text()),
        )
        suggestions = tuple(slot.passage.ref for slot in prompt.sources)
        stream = self._call(prompt, pick, budget, stop)
        yield Begin(tuple(allowed.values()), pick.label, pick.model, pick.local)
        raw = ""
        usage: Optional[dict[str, int]] = None
        try:
            for event in stream:
                if isinstance(event, Chunk):
                    yield event
                elif isinstance(event, _Done):
                    raw, usage = event.raw, event.usage
        except ProviderError as exc:
            logger.warning("assistant: the model failed: %s", exc)
            yield Final(
                AssistantReply(
                    ReplyKind.OFFLINE,
                    suggestions=suggestions[: self.SUGGESTIONS],
                    provider=pick.label,
                    model=pick.model,
                    redacted=redacted,
                    detail=message_of(exc),
                    collection=sent,
                    collection_decks=decks,
                )
            )
            return
        except _StoppedError:
            yield Final(
                AssistantReply(
                    ReplyKind.CANCELLED,
                    provider=pick.label,
                    model=pick.model,
                    collection=sent,
                    collection_decks=decks,
                )
            )
            return
        reply = self._auditor.audit(
            self._parser.parse(raw),
            verdict=verdict,
            allowed=allowed,
            support=support,
            canary=self._canary,
            suggestions=suggestions[: self.SUGGESTIONS],
            links=self._manual.matches(self._knowledge.tokenizer.words(text)),
        )
        logger.info(
            "assistant: reply %s, %d chars, %d citations, trimmed=%s, usage=%s",
            reply.kind.value,
            len(reply.markdown),
            len(reply.citations),
            reply.trimmed,
            usage,
        )
        yield Final(
            replace(
                reply,
                provider=pick.label,
                model=pick.model,
                usage=usage,
                redacted=redacted,
                collection=sent,
                collection_decks=decks,
            )
        )

    def _call(
        self,
        prompt: Any,
        pick: ModelPick,
        budget: ContextBudget,
        stop: Callable[[], bool],
    ) -> Iterator[Chunk | _Done]:
        """The stream, with its first characters held back; ends with one ``_Done``.

        Raises:
            ProviderError: The provider could not be built, or failed before or mid-stream.
            _StoppedError: The learner pressed Stop (the stream is closed first).
        """
        llm = (
            self._hub().llm(provider=pick.provider)
            if pick.provider
            else self._hub().llm()
        )
        stream = llm.stream_text(
            prompt.parts,
            system=prompt.system,
            temperature=budget.temperature,
            max_tokens=budget.max_tokens,
        )
        raw = ""
        usage: Optional[dict[str, int]] = None
        shown = 0
        try:
            for piece in stream:
                if stop():
                    raise _StoppedError()
                raw += piece.text
                usage = piece.usage or usage
                visible = self._parser.visible(raw)
                if len(visible) < self.HOLD_CHARS and not self._done_holding(visible):
                    continue
                if self._parser.sentinel_of(visible) or self._parser.may_be_sentinel(
                    visible[: self.HOLD_CHARS]
                ):
                    continue
                if len(visible) > shown:
                    yield Chunk(visible[shown:])
                    shown = len(visible)
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                close()
        yield _Done(raw, usage)

    @staticmethod
    def _done_holding(visible: str) -> bool:
        """A short answer that is plainly not a sentinel need not wait for 16 characters."""
        return "\n\n" in visible

    # --- helpers ------------------------------------------------------------------------
    def _pick(self) -> ModelPick:
        try:
            return self._chooser.pick()
        # Boundary: a chooser that cannot read the settings is a setup problem, said so.
        except Exception:
            logger.exception("assistant: could not choose a model")
            return ModelPick("", False, NEEDS_SETUP)

    def _suggestions(self, verdict: ScopeVerdict) -> tuple[SourceRef, ...]:
        hits = self._knowledge.search(verdict.query, k=self.SUGGESTIONS)
        return tuple(hit.passage.ref for hit in hits)

    def _relevant(self, hits: Sequence[Hit], query: str) -> set[str]:
        """The features a question is about: named in it, or whose guide was retrieved."""
        keys = {hit.passage.ref.key for hit in hits}
        terms = set(self._knowledge.tokenizer.terms(query))
        tokenizer = self._knowledge.tokenizer
        relevant = set()
        for plugin_id, name in self._facts.names().items():
            if self._facts.guide_of(plugin_id) in keys:
                relevant.add(plugin_id)
                continue
            for phrase in (name, plugin_id):
                named = tokenizer.terms(phrase)
                if named and set(named[-1:]) <= terms:
                    relevant.add(plugin_id)
        return relevant

    @staticmethod
    def _snapshot(
        collection: Optional[CollectionContext], text: str, budget: ContextBudget
    ) -> Optional[CollectionSnapshot]:
        """The collection facts for ``text``, within the budget (None when not shared)."""
        if collection is None:
            return None
        collection.set_max_chars(budget.collection_chars)
        return collection.snapshot(text)

    @staticmethod
    def _acting(snapshot: Optional[CollectionSnapshot]) -> set[str]:
        """The features the collection facts say act on what the question is about."""
        if snapshot is None:
            return set()
        return snapshot.acting()

    @staticmethod
    def _setup_text(setup: Optional[SetupSnapshot], only: Collection[str]) -> str:
        if setup is None:
            return ""
        try:
            return setup.text(only=only)
        # Boundary: an unreadable setup is not sent; the question is still answered.
        except Exception:
            logger.exception("assistant: could not read the setup")
            return ""


class _StoppedError(Exception):
    """The learner pressed Stop while the answer streamed."""


class _Done:
    """The end of a stream: everything the model wrote, and its usage."""

    def __init__(self, raw: str, usage: Optional[dict[str, int]]) -> None:
        self.raw = raw
        self.usage = usage
