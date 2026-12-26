"""What one answer is grounded in: its passages of every kind, the facts, the setup, the prompt.

The service asks once per question, after the scope guard let it through (ADR-047, ADR-058,
ADR-069). Everything is searched with the question's **search query**: the question itself, or,
after earlier turns, the standalone query the model rewrote it as
(:class:`~.answering.query_rewriter.QueryRewriter`). The question is what is answered. In order:

1. **What the query names** (:class:`~.knowledge.TopicResolver`): the features and samples,
   their guides and their code.
2. **What the last answer cited, on those topics**: up to ``ContextBudget.carried`` of its
   passages (its code first) that belong to a feature or sample the query names, shown first. A
   follow-up is most often about them; a question on a new topic names other features, and
   carries nothing. A follow-up directive (ADR-137) re-answers the previous question: it is
   searched with that question, and carries every passage the last answer cited, whatever it
   names, in the answer's language where their page has it.
3. **The passages, pool by pool** (:class:`~.knowledge.retrieval.PassagePicker`), each with its
   quota: the guides (each named guide's best piece first, then the guides they link to);
   Omnia's code and its companion repositories' (each named feature's package first; searched
   with the code's words for the learner's, :class:`~.knowledge.sources.CodeGlossary`); and,
   when the learner shares their collection, their card templates and notes
   (:meth:`~.collection.CollectionContext.pools`).
   A question about the card on the screen carries that card's note before them all (``S1``,
   ADR-146); its own copy in the notes' pool is then left out.
4. **The collection facts**, the **facts sheet** trimmed to the features the passages and
   the facts are about, and the **setup**.
5. **The prompt**: the conversation's earlier turns as messages, then the rest trimmed to the
   budget (a pool's fill goes before any reserved passage).
6. **What may be cited, and against what** (:class:`~.answering.prompting.SourceLedger`): each
   source by its marker; a guide's citation is checked against its whole section in every
   language, code against its piece, a template or a note against its own text; ``[F]`` against
   the facts, ``[C]`` against the collection facts. The agent's tools (ADR-070) add to the same
   ledger.

The budget decides what is picked: the one-call answer gets every pool; the agent's small pack
(:meth:`~.answering.prompting.ContextBudget.agent`) only the guides, the rest left to its tools.
An answer from the model's own knowledge (:meth:`~.answering.prompting.ContextBudget.own_knowledge`,
ADR-146) is grounded in nothing of Omnia's: the card, the learner's matching notes, no more.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass, field, replace
from typing import Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.answering.prompting import (
    AssistantPrompt,
    ContextBudget,
    OwnKnowledge,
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
        named: What the question's search query names.
        budget: The budget it was grounded within.
    """

    prompt: AssistantPrompt
    ledger: SourceLedger
    facts: str = ""
    collection: str = ""
    decks: tuple[str, ...] = ()
    named: Topics = field(default_factory=Topics)
    budget: ContextBudget = field(default_factory=ContextBudget)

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

    @property
    def topics(self) -> Optional[TopicResolver]:
        """Finds what a question names (the agent's guide and code tools search with it)."""
        return self._topics

    def ground(
        self,
        text: str,
        *,
        query: str = "",
        verdict: ScopeVerdict,
        history: Sequence[Turn],
        setup: Optional[SetupSnapshot],
        live_facts: Optional[LiveFacts],
        collection: Optional[CollectionContext],
        language: str,
        canary: str,
        budget: Optional[ContextBudget] = None,
        tools: str = "",
        directive: str = "",
        card: Optional[Passage] = None,
    ) -> Grounded:
        """Everything the answer to ``text`` is grounded in, searched with ``query`` (the
        question itself by default; within ``budget``, the one budget by default; ``tools``
        says what the agent's tools may read, ADR-070; ``directive``: ``text`` is the previous
        question, answered again as it says, from every passage its answer cited, ADR-137;
        ``card``: the note of the card on the screen the question is about, ADR-146).
        """
        budget = budget or ContextBudget()
        # Never the guard's reading of a short question with the last one after it: a
        # follow-up is searched with its standalone rewrite, a new topic with its own words.
        query = query or text
        named = self._topics.named(query) if self._topics else Topics()
        carried = (
            self._cited(history, language, budget.sources)
            if directive
            else self._carried(history, named, language, budget.carried)
        )
        hits = self.passages(query, named, collection, language, budget, carried)
        if card is not None:
            hits = self._carry([card], hits)
        snapshot = self._snapshot(collection, query, budget)
        sent = snapshot.text() if snapshot is not None else ""
        only = self._relevant(hits, query) | (
            snapshot.acting() if snapshot is not None else set()
        )
        facts = self._facts.text(live=live_facts, only=only) if budget.facts else ""
        prompt = self._prompts.build(
            text,
            hits=hits,
            facts=facts,
            setup=self._setup_text(setup, only) if budget.facts else "",
            history=history,
            language=language,
            general_anki=verdict.allows_general_anki,
            budget=budget,
            canary=canary,
            collection=sent,
            tools=tools,
            directive=directive,
            own=self._own(verdict),
            card=verdict.card,
        )
        return Grounded(
            prompt=prompt,
            ledger=self._ledger(prompt, facts, sent, budget, card),
            facts=facts,
            collection=sent,
            decks=snapshot.deck_names() if snapshot is not None else (),
            named=named,
            budget=budget,
        )

    def passages(
        self,
        query: str,
        named: Topics,
        collection: Optional[CollectionContext],
        language: str,
        budget: ContextBudget,
        carried: Sequence[Passage] = (),
    ) -> list[Hit]:
        """The passages of every kind the answer to ``query`` is shown (as ``budget`` says),
        after the ``carried`` ones."""
        code_k = (
            min(budget.max_code_passages, len(named.code) + budget.code_passages)
            if named.code
            else budget.code_passages
        )
        pools: list[Pool] = [self._knowledge.guide_pool(budget.passages, named.guides)]
        if code_k > 0:
            pools.append(
                replace(
                    self._knowledge.code_pool(code_k, named.code),
                    query=self._glossary.expand(query),
                )
            )
        if collection is not None and budget.card_sources:
            pools += collection.pools(query)
        # Every pool's reserved passages come first: a prompt trimmed to its budget loses a
        # pool's fill before any passage the question asked for by name.
        hits = self._picker.pick(query, pools, language=language)
        return self._carry(carried, hits)

    # --- helpers ------------------------------------------------------------------------
    @staticmethod
    def _own(verdict: ScopeVerdict) -> OwnKnowledge:
        """How much of the answer may be the model's own knowledge."""
        if verdict.own_knowledge_only:
            return OwnKnowledge.WHOLE
        if verdict.allows_own_knowledge:
            return OwnKnowledge.MARKED
        return OwnKnowledge.NONE

    def _carried(
        self, history: Sequence[Turn], named: Topics, language: str, most: int
    ) -> list[Passage]:
        """At most ``most`` of the passages the last in-scope answer cited that belong to what
        the query names (its code first, then its guides), in the answer's language where
        their page has it."""
        last = next((turn for turn in reversed(history) if turn.in_scope), None)
        if last is None or most <= 0 or not (named.guides or named.code):
            return []
        found = [self._knowledge.passage(pid, language) for pid in last.sources]
        code = [
            p
            for p in found
            if p is not None
            and p.ref.kind == "code"
            and any(p.ref.key == k or p.ref.key.startswith(f"{k}/") for k in named.code)
        ]
        guides = [
            p
            for p in found
            if p is not None
            and p.ref.kind in ("guide", "sample")
            and p.ref.key in named.guides
        ]
        return list(dict.fromkeys(code + guides))[:most]

    def _cited(
        self, history: Sequence[Turn], language: str, most: int
    ) -> list[Passage]:
        """At most ``most`` of the passages the last in-scope answer cited, in their order and
        in ``language`` where their page has it (what a directive answers again from).
        """
        last = next((turn for turn in reversed(history) if turn.in_scope), None)
        if last is None:
            return []
        found = [self._knowledge.passage(pid, language) for pid in last.sources]
        return list(dict.fromkeys(p for p in found if p is not None))[:most]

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
        self,
        prompt: AssistantPrompt,
        facts: str,
        sent: str,
        budget: ContextBudget,
        card: Optional[Passage] = None,
    ) -> SourceLedger:
        """The prompt's sources, the facts and the collection facts, by marker.

        Code, a template or a note is checked against, and shows, only what the model read
        of it: the prompt cuts a source to the budget's passage size characters, and the
        ``card`` on the screen to its card size.
        """
        ledger = SourceLedger(self._knowledge.section, cut=budget.passage_chars)
        for slot in prompt.sources:
            # By its id: a card cut to fit the model's window is another passage object.
            shown = card is not None and slot.passage.id == card.id
            cut = budget.card_chars if shown else 0
            ledger.carry(slot.passage, slot.marker, cut=cut)
        if facts:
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
