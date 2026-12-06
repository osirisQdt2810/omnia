"""What one answer is grounded in: its passages of every kind, the facts, the setup, the prompt.

The service asks once per question, after the scope guard let it through (ADR-047, ADR-058,
ADR-069). In order:

1. **What the question names** (:class:`~.knowledge.TopicResolver`): the features and samples,
   their guides and their code.
2. **The passages, pool by pool** (:class:`~.retrieval.PassagePicker`), each with its quota:
   the guides (each named guide's best piece first, then the guides they link to); Omnia's code
   and its companion repositories' (each named feature's package first; searched with the
   code's words for the learner's, :class:`~.knowledge.code.CodeGlossary`); and, when the
   learner shares their collection, their card templates and notes
   (:meth:`~.collection.CollectionContext.pools`).
3. **The collection facts**, the **facts sheet** trimmed to the features the passages and
   the facts are about, and the **setup**.
4. **The prompt**, trimmed to the budget (a pool's fill goes before any reserved passage).
5. **What may be cited, and against what**: each source by its marker; a guide's citation is
   checked against its whole section in every language, code against its piece, a template or
   a note against its own text; ``[F]`` against the facts, ``[C]`` against the collection facts.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass, field, replace
from typing import Optional

from omnia.core.assistant.collection import CollectionContext, CollectionSnapshot
from omnia.core.assistant.guard import ScopeVerdict
from omnia.core.assistant.knowledge import (
    FactSheet,
    LiveFacts,
    SourceRef,
    TopicResolver,
    Topics,
)
from omnia.core.assistant.knowledge.code import CodeGlossary
from omnia.core.assistant.knowledge_base import KnowledgeBase
from omnia.core.assistant.prompting import (
    AssistantPrompt,
    ContextBudget,
    PromptBuilder,
    SetupSnapshot,
    Turn,
)
from omnia.core.assistant.reply import Citation
from omnia.core.assistant.retrieval import Hit, PassagePicker, Pool
from omnia.core.logging import get_logger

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
#: Sources whose citation opens a page of their own in the reader (their text travels along).
_OWN_TEXT = frozenset({"code", "template", "note"})


@dataclass(frozen=True)
class Grounded:
    """One answer's grounding (see the module docstring).

    Attributes:
        prompt: What the model is sent.
        allowed: Each marker it may cite, with its source.
        support: Each marker's texts, what a paragraph citing it is checked against.
        facts: The facts sheet as sent.
        collection: The collection facts as sent (``""``: none were).
        decks: The decks those facts describe.
        named: What the question names.
        budget: The budget it was grounded within.
    """

    prompt: AssistantPrompt
    allowed: dict[str, Citation]
    support: dict[str, list[str]]
    facts: str = ""
    collection: str = ""
    decks: tuple[str, ...] = ()
    named: Topics = field(default_factory=Topics)
    budget: ContextBudget = field(default_factory=ContextBudget)

    @property
    def collection_sources(self) -> str:
        """The learner's card templates and notes sent, exactly as sent ("What is sent")."""
        cut = self.budget.passage_chars
        return "\n\n".join(
            f"{slot.passage.ref.label}:\n{slot.passage.text[:cut]}"
            for slot in self.prompt.sources
            if slot.passage.ref.kind in ("template", "note")
        )

    @property
    def suggestions(self) -> tuple[SourceRef, ...]:
        """The guide sections sent, to offer when there is no answer (they open in the reader)."""
        return tuple(
            slot.passage.ref
            for slot in self.prompt.sources
            if slot.passage.ref.kind in ("guide", "sample")
        )


class Grounding:
    """Grounds one answer (see the module docstring).

    Args:
        knowledge: The guides' and the code's indexes.
        facts: The facts sheet.
        prompts: Builds the prompt.
        topics: Finds what a question names (none: nothing is reserved).
    """

    #: Code passages for a question naming no feature, and the most for one naming several.
    CODE_PASSAGES = 2
    MAX_CODE_PASSAGES = 5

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
    ) -> Grounded:
        """Everything the answer to ``text`` is grounded in (within ``budget``, the one
        budget by default)."""
        budget = budget or ContextBudget()
        named = self._topics.named(verdict.query) if self._topics else Topics()
        hits = self.passages(verdict.query, named, collection, language, budget)
        snapshot = self._snapshot(collection, text, budget)
        sent = snapshot.text() if snapshot is not None else ""
        only = self._relevant(hits, verdict.query) | (
            snapshot.acting() if snapshot is not None else set()
        )
        facts = self._facts.text(live=live_facts, only=only)
        prompt = self._prompts.build(
            text,
            hits=hits,
            facts=facts,
            setup=self._setup_text(setup, only),
            history=history,
            language=language,
            general_anki=verdict.allows_general_anki,
            budget=budget,
            canary=canary,
            collection=sent,
        )
        allowed, support = self._citable(prompt, facts, sent, budget.passage_chars)
        return Grounded(
            prompt=prompt,
            allowed=allowed,
            support=support,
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
    ) -> list[Hit]:
        """The passages of every kind the answer to ``query`` is shown."""
        code_k = (
            min(self.MAX_CODE_PASSAGES, len(named.code) + 2)
            if named.code
            else self.CODE_PASSAGES
        )
        pools: list[Pool] = [
            self._knowledge.guide_pool(budget.passages, named.guides),
            replace(
                self._knowledge.code_pool(code_k, named.code),
                query=self._glossary.expand(query),
            ),
        ]
        if collection is not None:
            pools += collection.pools(query)
        # Every pool's reserved passages come first: a prompt trimmed to its budget loses a
        # pool's fill before any passage the question asked for by name.
        return self._picker.pick(query, pools, language=language)

    # --- helpers ------------------------------------------------------------------------
    def _citable(
        self, prompt: AssistantPrompt, facts: str, sent: str, cut: int
    ) -> tuple[dict[str, Citation], dict[str, list[str]]]:
        """Each marker's source, and what a paragraph citing it is checked against.

        Code, a template or a note is checked against, and shows, only what the model read
        of it: the prompt cuts a source to ``cut`` characters.
        """
        allowed: dict[str, Citation] = {}
        support: dict[str, list[str]] = {}
        for slot in prompt.sources:
            ref = slot.passage.ref
            own = ref.kind in _OWN_TEXT
            read = slot.passage.text[:cut]
            allowed[slot.marker] = Citation(
                slot.marker, ref, slot.passage.language, text=read if own else ""
            )
            if own:
                support[slot.marker] = [read]
                continue
            section = self._knowledge.section(ref)
            support[slot.marker] = [p.text for p in section] or [slot.passage.text]
        allowed["F"] = Citation("F", FACTS_REF, "en")
        support["F"] = [facts]
        if sent:
            allowed["C"] = Citation("C", COLLECTION_REF, "en")
            support["C"] = [sent]
        return allowed, support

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
        if collection is None:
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
