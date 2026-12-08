"""What one answer is grounded in: its passages of every kind, the facts, the setup, the prompt.

The service asks once per question, after the scope guard let it through (ADR-047, ADR-058,
ADR-069). In order:

1. **What the question names** (:class:`~.knowledge.TopicResolver`): the features and samples,
   their guides and their code; for a follow-up that names none, what the thread was about
   (:class:`~.answering.follow_up.FollowUp`).
2. **The passages, pool by pool** (:class:`~.knowledge.retrieval.PassagePicker`), each with its
   quota, a follow-up's searched with its thread's words weighing less and led by the passages
   the last answer cited: the guides (each named guide's best piece first, then the guides they link to);
   Omnia's code and its companion repositories' (each named feature's package first; searched
   with the code's words for the learner's, :class:`~.knowledge.sources.CodeGlossary`); and,
   when the learner shares their collection, their card templates and notes
   (:meth:`~.collection.CollectionContext.pools`).
3. **The collection facts**, the **facts sheet** trimmed to the features the passages and
   the facts are about, and the **setup**.
4. **The prompt**, trimmed to the budget (a pool's fill goes before any reserved passage).
5. **What may be cited, and against what** (:class:`~.answering.prompting.SourceLedger`): each
   source by its marker; a guide's citation is checked against its whole section in every
   language, code against its piece, a template or a note against its own text; ``[F]`` against
   the facts, ``[C]`` against the collection facts. The agent's tools (ADR-070) add to the same
   ledger.

The budget decides what is picked: the one-call answer gets every pool; the agent's small pack
(:meth:`~.answering.prompting.ContextBudget.agent`) only the guides, the rest left to its tools.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass, field, replace
from typing import Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.answering.follow_up import (
    FollowUp,
    ThreadFocus,
)
from omnia.core.intelligence.assistant.answering.prompting import (
    AssistantPrompt,
    ContextBudget,
    PromptBuilder,
    SetupSnapshot,
    SourceLedger,
    Turn,
)
from omnia.core.intelligence.assistant.collection import (
    CollectionContext,
    CollectionSnapshot,
)
from omnia.core.intelligence.assistant.guard import ScopeVerdict
from omnia.core.intelligence.assistant.knowledge import (
    FactSheet,
    LiveFacts,
    Passage,
    SourceRef,
    TopicResolver,
    Topics,
)
from omnia.core.intelligence.assistant.knowledge.knowledge_base import KnowledgeBase
from omnia.core.intelligence.assistant.knowledge.retrieval import (
    Hit,
    PassagePicker,
    Pool,
)
from omnia.core.intelligence.assistant.knowledge.sources import CodeGlossary
from omnia.core.intelligence.assistant.reply import Citation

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


@dataclass(frozen=True)
class Grounded:
    """One answer's grounding (see the module docstring).

    Attributes:
        prompt: What the model is sent.
        ledger: Every source it may cite (the agent's tools add theirs to it).
        facts: The facts sheet as sent.
        collection: The collection facts as sent (``""``: none were).
        decks: The decks those facts describe.
        named: What the question names (a follow-up naming none: what its thread was about).
        budget: The budget it was grounded within.
        focus: How the question was read with its thread (the agent's searches lean on it).
    """

    prompt: AssistantPrompt
    ledger: SourceLedger
    facts: str = ""
    collection: str = ""
    decks: tuple[str, ...] = ()
    named: Topics = field(default_factory=Topics)
    budget: ContextBudget = field(default_factory=ContextBudget)
    focus: ThreadFocus = field(default_factory=ThreadFocus)

    @property
    def allowed(self) -> dict[str, Citation]:
        """Each marker the model may cite, with its source."""
        return self.ledger.allowed()

    @property
    def support(self) -> dict[str, list[str]]:
        """Each marker's texts, what a paragraph citing it is checked against."""
        return self.ledger.support()

    @property
    def suggestions(self) -> tuple[SourceRef, ...]:
        """The guide sections sent, each once, to offer when there is no answer (they open in
        the reader): two pieces of one long section are one section to read."""
        return tuple(
            dict.fromkeys(
                slot.passage.ref
                for slot in self.prompt.sources
                if slot.passage.ref.kind in ("guide", "sample")
            )
        )


class Grounding:
    """Grounds one answer (see the module docstring).

    Args:
        knowledge: The guides' and the code's indexes.
        facts: The facts sheet.
        prompts: Builds the prompt.
        topics: Finds what a question names (none: nothing is reserved).
    """

    def __init__(
        self,
        knowledge: KnowledgeBase,
        facts: FactSheet,
        prompts: PromptBuilder,
        *,
        topics: Optional[TopicResolver] = None,
    ) -> None:
        self._knowledge = knowledge
        self._facts = facts
        self._prompts = prompts
        self._topics = topics
        self._glossary = CodeGlossary(knowledge.tokenizer)
        self._picker = PassagePicker()
        self._follow_up = FollowUp(knowledge, topics)

    @property
    def topics(self) -> Optional[TopicResolver]:
        """Finds what a question names (the agent's guide and code tools search with it)."""
        return self._topics

    def ground(
        self,
        text: str,
        *,
        verdict: ScopeVerdict,
        history: Sequence[Turn],
        setup: Optional[SetupSnapshot],
        live_facts: Optional[LiveFacts],
        collection: Optional[CollectionContext],
        language: str,
        canary: str,
        budget: Optional[ContextBudget] = None,
        tools: str = "",
    ) -> Grounded:
        """Everything the answer to ``text`` is grounded in (within ``budget``, the one
        budget by default; ``tools`` says what the agent's tools may read, ADR-070)."""
        budget = budget or ContextBudget()
        # Searched with the question itself, never the guard's reading of a short question
        # with the last one after it: a follow-up leans on its thread through ``focus``, its
        # words weighing less; a new topic ("how do I sync…?") is not pulled back to the last.
        focus = self._follow_up.read(text, history, language=language, budget=budget)
        named = self._topics.named(text) if self._topics else Topics()
        hits = self.passages(text, named, collection, language, budget, focus)
        if focus.follows and not (named.guides or named.code):
            named = focus.topics
        snapshot = self._snapshot(collection, text, budget)
        sent = snapshot.text() if snapshot is not None else ""
        only = self._relevant(hits, text) | (
            snapshot.acting() if snapshot is not None else set()
        )
        facts = self._facts.text(live=live_facts, only=only)
        prompt = self._prompts.build(
            text,
            hits=hits,
            facts=facts,
            setup=self._setup_text(setup, only),
            history=focus.history,
            language=language,
            general_anki=verdict.allows_general_anki,
            budget=budget,
            canary=canary,
            collection=sent,
            tools=tools,
        )
        return Grounded(
            prompt=prompt,
            ledger=self._ledger(prompt, facts, sent, budget.passage_chars),
            facts=facts,
            collection=sent,
            decks=snapshot.deck_names() if snapshot is not None else (),
            named=named,
            budget=budget,
            focus=focus,
        )

    def passages(
        self,
        query: str,
        named: Topics,
        collection: Optional[CollectionContext],
        language: str,
        budget: ContextBudget,
        focus: Optional[ThreadFocus] = None,
    ) -> list[Hit]:
        """The passages of every kind the answer to ``query`` is shown (as ``budget`` says);
        a follow-up's (``focus``) searched on its thread, after what it carries."""
        focus = focus or ThreadFocus()
        code_k = (
            min(budget.max_code_passages, len(named.code) + budget.code_passages)
            if named.code
            else budget.code_passages
        )
        pools: list[Pool] = [
            focus.lean(self._knowledge.guide_pool(budget.passages), named)
        ]
        if code_k > 0:
            code = focus.lean(self._knowledge.code_pool(code_k), named, code=True)
            pools.append(
                replace(
                    code,
                    query=self._glossary.expand(query),
                    context=self._glossary.expand(code.context) if code.context else "",
                )
            )
        if collection is not None and budget.card_sources:
            pools += collection.pools(query)
        # Every pool's reserved passages come first: a prompt trimmed to its budget loses a
        # pool's fill before any passage the question asked for by name.
        hits = self._picker.pick(query, pools, language=language)
        return self._carry(focus.carried[: budget.carried], hits)

    # --- helpers ------------------------------------------------------------------------
    @staticmethod
    def _carry(carried: Sequence[Passage], hits: Sequence[Hit]) -> list[Hit]:
        """``carried`` first (a follow-up is most often about what the last answer cited),
        then ``hits`` without the pieces they repeat."""
        if not carried:
            return list(hits)
        chunks = {passage.chunk for passage in carried}
        return [Hit(passage, 0.0) for passage in carried] + [
            hit for hit in hits if hit.passage.chunk not in chunks
        ]

    def _ledger(
        self, prompt: AssistantPrompt, facts: str, sent: str, cut: int
    ) -> SourceLedger:
        """The prompt's sources, the facts and the collection facts, by marker.

        Code, a template or a note is checked against, and shows, only what the model read
        of it: the prompt cuts a source to ``cut`` characters.
        """
        ledger = SourceLedger(self._knowledge.section, cut=cut)
        for slot in prompt.sources:
            ledger.carry(slot.passage, slot.marker)
        ledger.enter_text("F", FACTS_REF, facts)
        if sent:
            ledger.enter_text("C", COLLECTION_REF, sent)
        return ledger

    def _relevant(self, hits: Sequence[Hit], query: str) -> set[str]:
        """The features a question is about: named in it, or whose guide was retrieved."""
        keys = {hit.passage.ref.key for hit in hits}
        tokenizer = self._knowledge.tokenizer
        terms = set(tokenizer.terms(query))
        relevant = set()
        for plugin_id, name in self._facts.names().items():
            if self._facts.guide_of(plugin_id) in keys:
                relevant.add(plugin_id)
                continue
            for phrase in (name, plugin_id):
                words = tokenizer.terms(phrase)
                if words and set(words[-1:]) <= terms:
                    relevant.add(plugin_id)
        return relevant

    @staticmethod
    def _snapshot(
        collection: Optional[CollectionContext], text: str, budget: ContextBudget
    ) -> Optional[CollectionSnapshot]:
        """The collection facts for ``text``, within the budget (None when not shared)."""
        if collection is None or budget.collection_chars <= 0:
            return None
        collection.set_max_chars(budget.collection_chars)
        return collection.snapshot(text)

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
