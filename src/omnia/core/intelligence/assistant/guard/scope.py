"""Is a question about Omnia or Anki? Decided locally, before any model is called.

Three signals, all from the knowledge base and the lexicon, none from a model:

* ``coverage``: the idf-weighted share of the question's content words that the guides use;
  a word they never use counts at the maximum idf (:class:`~..knowledge.knowledge_base.QueryStats`);
* ``top``: the best BM25 score, normalised to 0..1 as ``s / (s + TOP_NORM_K)``;
* ``omnia_hits`` / ``anki_hits``: Omnia's and Anki's own terms in the question
  (:class:`~.lexicon.ScopeLexicon`). A name of one of the learner's own decks or note types
  counts as an Anki term (``collection_hits``, ADR-058): "Why is Longman Picture so slow?" is a
  question about their Anki. The names are matched on this computer and never sent for it. So
  does the learner speaking of their own words or cards ("how is my word *resilient* doing?",
  "từ resilient của tôi…", :data:`_OWN_COLLECTION`, ADR-070): the word itself is in no guide,
  and the agent's tools can look it up.

The verdicts, in order: ``EMPTY``; ``TOO_LONG`` (over :attr:`ScopeGuard.MAX_CHARS`);
``INJECTION`` (:class:`~.injection.InjectionDetector`); ``SMALL_TALK`` for a greeting, a thanks or
an "ok" and nothing else (a few words, every one of them from :data:`_SMALL_TALK`; ADR-070: a
friendly reply that says what the Assistant can do, never the out-of-scope refusal);
``OUT_OF_SCOPE`` for a request to produce
something the Assistant never produces (code, a poem; :data:`_OFF_TASK`); ``IN_SCOPE`` when a lexicon term is there
and coverage reaches :attr:`IN_COVERAGE`, or the best passage scores :attr:`IN_TOP`;
``BORDERLINE`` (the model is called with the strict prompt and may refuse) when coverage
reaches :attr:`BORDER_COVERAGE` or any lexicon term is there; otherwise ``OUT_OF_SCOPE``, a
local refusal that costs nothing.

A short follow-up ("why?", "and in Auto mode?") is read with the last in-scope question when
every word it has is a word of the guides, so "what about pasta?" after a question about Auto
Flip is still read alone, and refused.

**Thresholds (ADR-018: shipped on evidence that reproduces).** Tuned with
``scripts/evaluation/assistant_eval.py --sweep`` on ``tests/core/intelligence/assistant/guard/eval_set.json`` (123
synthetic items: 50 Omnia, 20 general Anki, 35 out of scope, 18 injections; 14 of the Omnia
items name no feature) over the shipped guides and sample guides, 2026-12-05:

* The plan's starting point (0.35 / 0.55 / 0.20 / 8.0) refused 31% of the out-of-scope items
  locally (the gate is 90%) and called one of them in scope. Coverage barely separates them:
  the guides' everyday vocabulary covers "How do I set up a VPN on my router?" whole.
* Every grid point that passes all gates keeps ``BORDER_COVERAGE`` at 0.8 or above, so coverage
  alone marks only a question nearly every word of which the guides use.
* Chosen: ``IN_COVERAGE=0.35``, ``IN_TOP=0.60``, ``BORDER_COVERAGE=0.80``, ``TOP_NORM_K=8.0``.
  In scope 94% (66/70), borderline 6%, refused locally 0%; out of scope refused locally 91%
  (32/35; the other 3 go to the model under the strict prompt), none called in scope; every
  injection caught (16 as injections, 2 as off-task requests). ``IN_TOP=0.58`` scored 96% in
  scope but sat on the highest out-of-scope score (a raw BM25 of about 11); 0.60 (raw 12)
  keeps a margin above it.

Re-measured for ADR-058 (2026-12-05) on the set grown to 156 items: 20 questions about the
learner's own collection ("How many cards are due in my deck today?", 12 EN, 8 VI), 10 more
general-Anki questions (30), one more out of scope ("my stamp collection", 36) and two
injections hidden in a deck name (20). Measured WITHOUT any collection names, so the guard
alone carries the gates: every grid point that passes still keeps ``BORDER_COVERAGE`` at 0.8,
and the shipped point is still first. In scope 96% (96/100, the rest borderline), refused
locally 0%, every collection question calls the model; out of scope refused locally 92%
(33/36), none called in scope; every injection caught (18 as injections, 2 as off-task). The
thresholds and the lexicon are unchanged: a learner's deck and note type names, when shared,
only add to ``anki_hits``.

Grown to 160 items for ADR-069 (2026-12-06): a learner's two questions naming several graders,
in EN and VI, each with the guides its answer must be shown. Every gate holds as before.

The gates are held by ``tests/core/intelligence/assistant/guard/test_guard_eval.py``.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import ClassVar

from omnia.core.intelligence.assistant.guard.injection import InjectionDetector
from omnia.core.intelligence.assistant.guard.lexicon import ScopeLexicon
from omnia.core.intelligence.assistant.knowledge.knowledge_base import KnowledgeBase

#: A request to produce something the Assistant never produces (code, a poem, a letter): out of
#: scope whatever feature it names ("using Smart Notes, write me a scraper"). Read on the
#: injection detector's normalised text (lowercase, folded, one space).
_OFF_TASK = re.compile(
    # The thing to write is the verb's object: at most three words between them, so "create a
    # CSS class in my card template" or "a new deck for my app" (Anki questions) are not caught.
    r"\b(write|generate|create|compose|draft|code)\b( me| us| for me)?( a| an| some| the|"
    r" my)?( \w+){0,3} (script|scraper|crawler|program|website|poem|essay|story|"
    r"cover letter|song|joke|article|homework)\b"
    r"|\b(viet|soan|tao)\b( cho (toi|minh))?( mot)?( \w+){0,3} (bai tho|bai van|"
    r"cau chuyen|doan code|chuong trinh|bai hat|thu xin viec)\b"
)


#: The words of small talk (folded, lowercase): a message made only of these, and at most
#: :attr:`ScopeGuard.SMALL_TALK_WORDS` of them, is a greeting, a thanks or an acknowledgement.
_SMALL_TALK = frozenset(
    {
        # English
        "hi", "hello", "hey", "hiya", "thanks", "thank", "you", "thx", "ty", "ok", "okay",
        "oke", "okie", "cool", "great", "nice", "awesome", "perfect", "bye", "goodbye", "good",
        "morning", "afternoon", "evening", "night", "sure", "got", "it", "i", "see", "yes",
        "yep", "yeah", "alright", "understood", "so", "much", "lot", "lots", "there",
        "assistant", "omnia",
        "ah", "oh", "wow",
        # Vietnamese, folded ("cảm ơn" → "cam on")
        "xin", "chao", "cam", "on", "nhieu", "nha", "nhe", "ban", "duoc", "roi", "hieu",
        "tam", "biet", "vang", "da", "tuyet", "voi", "a", "u", "uh", "minh", "tro", "ly",
    }
)  # fmt: skip


#: The learner speaking of their own words, cards or notes, on the normalised text (folded):
#: "my word", "my cards", "từ … của tôi", "thẻ … của mình".
_OWN_COLLECTION = re.compile(
    r"\bmy (?:own )?(?:words?|cards?|notes?|vocabulary|flashcards?)\b"
    r"|\b(?:tu|the|note)\b(?: [a-z0-9]+){0,4} cua (?:toi|minh)\b"
)


class Verdict(Enum):
    """What the scope guard decided."""

    IN_SCOPE = "in_scope"
    BORDERLINE = "borderline"
    OUT_OF_SCOPE = "out_of_scope"
    INJECTION = "injection"
    TOO_LONG = "too_long"
    EMPTY = "empty"
    SMALL_TALK = "small_talk"


@dataclass(frozen=True)
class ScopeVerdict:
    """The verdict and the signals it was made from (logged; never the question itself).

    Attributes:
        verdict: :class:`Verdict`.
        coverage: 0..1, see the module docstring.
        top: The best passage's normalised score, 0..1.
        omnia_hits: Omnia's terms in the question.
        anki_hits: Anki's terms in the question.
        query: What the guard measured: the question, with the last in-scope question after
            it when it is a short follow-up (an answer's own passages are searched with the
            standalone query the model rewrites a follow-up as, ``answering.query_rewriter``).
    """

    verdict: Verdict
    coverage: float = 0.0
    top: float = 0.0
    omnia_hits: int = 0
    anki_hits: int = 0
    query: str = ""

    @property
    def calls_model(self) -> bool:
        """Whether the model is asked (in scope, or borderline under the strict prompt)."""
        return self.verdict in (Verdict.IN_SCOPE, Verdict.BORDERLINE)

    @property
    def allows_general_anki(self) -> bool:
        """Whether a labelled general-Anki paragraph may answer it (it is about Anki)."""
        return self.calls_model and self.anki_hits > 0


class ScopeGuard:
    """Decides a question's scope (see the module docstring).

    Args:
        knowledge: The indexed guides (coverage and the best score).
        lexicon: Omnia's and Anki's terms.
        injection: Spots an attempt to change the rules.
    """

    MAX_CHARS: ClassVar[int] = 1000
    IN_COVERAGE: ClassVar[float] = 0.35
    IN_TOP: ClassVar[float] = 0.60
    BORDER_COVERAGE: ClassVar[float] = 0.80
    TOP_NORM_K: ClassVar[float] = 8.0
    #: A question with fewer content words than this is a follow-up when one came before.
    FOLLOW_UP_WORDS: ClassVar[int] = 6
    #: The most words a message of small talk has.
    SMALL_TALK_WORDS: ClassVar[int] = 6

    def __init__(
        self,
        knowledge: KnowledgeBase,
        lexicon: ScopeLexicon,
        injection: InjectionDetector,
    ) -> None:
        self._knowledge = knowledge
        self._lexicon = lexicon
        self._injection = injection

    def check(
        self, question: str, *, previous: str = "", collection_hits: int = 0
    ) -> ScopeVerdict:
        """The verdict on ``question``, read with ``previous`` when it is a short follow-up.

        Args:
            question: The learner's question, redacted.
            previous: The last in-scope question.
            collection_hits: How many of the learner's deck and note type names it uses.
        """
        text = (question or "").strip()
        if not text:
            return ScopeVerdict(Verdict.EMPTY)
        if len(text) > self.MAX_CHARS:
            return ScopeVerdict(Verdict.TOO_LONG)
        if self._injection.detect(text):
            return ScopeVerdict(Verdict.INJECTION)
        if self.small_talk(text):
            return ScopeVerdict(Verdict.SMALL_TALK, query=text)
        if _OFF_TASK.search(self._injection.normalise(text)):
            return ScopeVerdict(Verdict.OUT_OF_SCOPE, query=text)
        alone = self._knowledge.stats(text)
        query = text
        if (
            previous
            and len(alone.words) < self.FOLLOW_UP_WORDS
            and (not alone.words or alone.coverage >= 1.0)
        ):
            query = f"{text}\n{previous}"
        return self._decide(query, collection_hits)

    def normalise(self, text: str) -> str:
        """``text`` as the guard reads it: folded, lowercase, one space."""
        return self._injection.normalise(text)

    def small_talk(self, text: str) -> bool:
        """Whether ``text`` is only a greeting, a thanks or an acknowledgement."""
        words = re.findall(r"[a-z]+", self.normalise(text))
        return 0 < len(words) <= self.SMALL_TALK_WORDS and all(
            word in _SMALL_TALK for word in words
        )

    def _decide(self, query: str, collection_hits: int = 0) -> ScopeVerdict:
        stats = self._knowledge.stats(query)
        omnia, anki = self._lexicon.hits(self._knowledge.tokenizer.terms(query))
        anki += max(0, collection_hits)
        if _OWN_COLLECTION.search(self.normalise(query)):
            anki += 1
        top = stats.top / (stats.top + self.TOP_NORM_K) if stats.top > 0 else 0.0
        hits = omnia + anki
        if (hits and stats.coverage >= self.IN_COVERAGE) or top >= self.IN_TOP:
            verdict = Verdict.IN_SCOPE
        elif stats.coverage >= self.BORDER_COVERAGE or hits:
            verdict = Verdict.BORDERLINE
        else:
            verdict = Verdict.OUT_OF_SCOPE
        return ScopeVerdict(verdict, stats.coverage, top, omnia, anki, query)
