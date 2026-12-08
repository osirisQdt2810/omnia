"""The passages one answer is shown: each named topic first, then the best of the rest, per pool.

:meth:`LexicalRetriever.search` gives the best passage of each section, which is what the
sections offered under "the guides don't say" want. An answer wants more (ADR-069):

* **What the question names comes first.** A question naming three features is answered from
  their three guides. Ranking alone filled a small budget with one long page that mentions all
  three; so the best piece of each named topic is reserved before anything is ranked.
* **Pieces, not sections.** A long section is cut into several passages; the table that answers
  a question can be the third piece of a section whose first piece ranks higher. Each piece may
  be picked; only a piece's translation is never picked twice.
* **Then the guides they point to.** A guide sends its reader on for what it does not repeat
  ("Grading order: see Grading Status"). The best piece of each guide a reserved piece links
  to is reserved next, when the pool links (:attr:`Pool.links`): the order of the graders is in
  Grading Status's guide, and a question naming three graders never names it.
* **Then the rest, a named topic's strong pieces first**: a piece of a named topic that scores at
  least :attr:`PassagePicker.STRONG` of the pool's best, then everything else by score.
* **A follow-up leans on its thread**: the thread's words (:attr:`Pool.context`) count at
  :attr:`PassagePicker.CONTEXT_WEIGHT` of the question's own, and the thread's topics' pieces
  rank before the rest (:attr:`Pool.on_topic`).
* **In the answer's language**: a piece is shown in the language the answer is asked in when
  its page has it, so a Vietnamese answer is written from (and checked against) Vietnamese.
* **Per pool, with its own quota**: guides, Omnia's code, the learner's card templates and notes
  are ranked apart, each against its own index (their scores do not compare), and each may
  fill only its own share of the prompt. The pools' reserved passages come before any pool's
  fill, so a prompt trimmed to its budget loses a fill first.

Pure: stdlib only.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import ClassVar, Optional

from omnia.core.intelligence.assistant.knowledge.retrieval.lexical import (
    LexicalRetriever,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.retriever import Hit


@dataclass(frozen=True)
class Pool:
    """One kind of source to pick from.

    Attributes:
        retriever: Its index.
        k: How many of its passages may be picked.
        named: The keys the question names (a guide's key; a code folder, which covers what
            is under it), in the order it names them.
        links: Follow the links of its reserved pieces to other guides (guides only).
        query: What this pool is searched for, when not the question itself (the code is
            searched with the code's words added).
        context: A follow-up's thread (its last questions, what their answers cited): its
            words count at :attr:`PassagePicker.CONTEXT_WEIGHT` of the question's.
        on_topic: Every piece of a ``named`` topic ranks before the rest, whatever it scores
            (a follow-up stays on its thread's topics).
    """

    retriever: LexicalRetriever
    k: int
    named: tuple[str, ...] = ()
    links: bool = False
    query: Optional[str] = None
    context: str = ""
    on_topic: bool = False


class PassagePicker:
    """Picks the passages an answer is shown (see the module docstring)."""

    #: A named topic's piece scoring at least this share of its pool's best ranks before the
    #: rest of the pool.
    STRONG: ClassVar[float] = 0.75
    #: What a word of a follow-up's thread weighs against a word of the question itself: the
    #: thread steers the search, the question decides it.
    CONTEXT_WEIGHT: ClassVar[float] = 0.5

    def pick(self, query: str, pools: Sequence[Pool], *, language: str) -> list[Hit]:
        """The passages for ``query``: every pool's reserved ones, then every pool's fill."""
        reserved: list[Hit] = []
        filled: list[Hit] = []
        for pool in pools:
            first, rest = self._pool(query if pool.query is None else pool.query, pool)
            reserved += [self._in(language, hit, pool) for hit in first]
            filled += [self._in(language, hit, pool) for hit in rest]
        return reserved + filled

    def _pool(self, query: str, pool: Pool) -> tuple[list[Hit], list[Hit]]:
        if pool.k <= 0:
            return [], []
        best: dict[tuple[str, str, int, int], Hit] = {}
        for hit in pool.retriever.scored(
            query, context=pool.context, weight=self.CONTEXT_WEIGHT
        ):
            best.setdefault(hit.passage.chunk, hit)
        pieces = list(best.values())
        reserved = self._reserve(pieces, pool.named, pool.k, [])
        if pool.links:
            reserved = self._reserve(pieces, _linked(reserved), pool.k, reserved)
        top = pieces[0].score if pieces else 0.0
        rest = [hit for hit in pieces if hit not in reserved]
        # A stable sort: within each group the pool's ranking stands.
        rest.sort(key=lambda hit: not self._first(hit, pool, top))
        return reserved, rest[: pool.k - len(reserved)]

    @staticmethod
    def _reserve(
        pieces: Sequence[Hit], keys: Sequence[str], k: int, reserved: list[Hit]
    ) -> list[Hit]:
        """``reserved`` and the best piece of each of ``keys`` (one each, at most ``k`` in all)."""
        reserved = list(reserved)
        for key in keys:
            if len(reserved) >= k:
                break
            if any(_owns(key, hit) for hit in reserved):
                continue
            hit = next((h for h in pieces if _owns(key, h)), None)
            if hit is not None:
                reserved.append(hit)
        return reserved

    def _first(self, hit: Hit, pool: Pool, top: float) -> bool:
        """Whether ``hit`` ranks before the rest: a named topic's piece that is strong, or
        any of its pieces in a pool kept on its topics."""
        on = any(_owns(key, hit) for key in pool.named)
        return on and (pool.on_topic or hit.score >= self.STRONG * top)

    @staticmethod
    def _in(language: str, hit: Hit, pool: Pool) -> Hit:
        shown = pool.retriever.variant(hit.passage, language)
        return Hit(shown, hit.score) if shown is not None else hit


#: A link from one guide to another: ``](../grading-status/README.md)`` names ``grading-status``.
_GUIDE_LINK = re.compile(r"\]\(\.\./([a-z0-9][a-z0-9-]*)/")


def _linked(hits: Sequence[Hit]) -> list[str]:
    """The guides ``hits`` link to, in the order they first do."""
    found: list[str] = []
    for hit in hits:
        for key in _GUIDE_LINK.findall(hit.passage.text):
            if key != hit.passage.ref.key and key not in found:
                found.append(key)
    return found


def _owns(key: str, hit: Hit) -> bool:
    """Whether ``hit`` belongs to the topic ``key`` (a code folder covers its subfolders)."""
    own = hit.passage.ref.key
    return own == key or own.startswith(f"{key}/")
