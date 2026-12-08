"""How a follow-up question leans on the thread before it (:class:`FollowUp`).

A learner asked how Voice Answer works, then: "the step 'So sánh toàn bộ: …' — what is it for,
is it shown, is its output in [0,1]?". The follow-up names no feature; read alone, its words
found Memory Stages' templates and the AI settings, and the answer cited them. So a question is
read with the thread (:class:`ThreadFocus`):

* **Whether it follows.** A question naming a feature or sample the thread has not been about
  is a new topic: it wins, and is read alone. Otherwise it follows when it has no words of its
  own ("why?"); when it points back — a word like "it", "this", "nó", "này" (:data:`_BACK`),
  an opening "and", "còn" (:data:`_CONTINUES`), or a quoted phrase the last turn holds ("the
  step 'So sánh toàn bộ'");
  or when at least :attr:`FollowUp.RELATED` of its words, each weighed by how rare it is in the
  guides, are words of the last turn (its question and answer). "How do I sync between two
  computers?" after a question about Voice Answer does none of these, and is read alone.
* **Its topics**: when it names none, the thread's (newest turn first: what its question named,
  then where the sources its answer cited sit). Their guides and code are reserved, and their
  pieces rank before any other's (:attr:`~..knowledge.retrieval.Pool.on_topic`), in the pack
  and in the agent's searches: read alone, the follow-up's own words ("so sánh", "toàn bộ")
  rank Memory Stages' templates first.
* **What a follow-up is searched with**: its own words, then the thread's (the last questions
  and the titles of what their answers cited) at
  :attr:`~..knowledge.retrieval.PassagePicker.CONTEXT_WEIGHT` of a question word: the thread
  steers, the question decides.
* **What it carries**: up to ``ContextBudget.carried`` passages the last answer cited (its
  code first: the agent's pack holds no code of its own), shown again, first: a follow-up is
  most often about them. They enter the question's
  :class:`~.prompting.SourceLedger` like any passage, so a tool that finds one again names it
  rather than sending it twice.
* **The history** the prompt shows, follow-up or not: each turn's question, and its answer
  without its markers (they named that turn's sources, not this one's), cut to the budget by
  keeping the answer's first line and the lines sharing the most rare words with the new
  question ("So sánh toàn bộ: …" is the line the follow-up quotes).

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from typing import ClassVar, Optional

from omnia.core.intelligence.assistant.answering.prompting import ContextBudget, Turn
from omnia.core.intelligence.assistant.knowledge.knowledge_base import KnowledgeBase
from omnia.core.intelligence.assistant.knowledge.passage import Passage
from omnia.core.intelligence.assistant.knowledge.retrieval.picker import Pool
from omnia.core.intelligence.assistant.knowledge.topics import TopicResolver, Topics

#: A marker group of an earlier answer (``[S3]``, ``[S1, F]``, ``[ANKI]``).
_MARKERS = re.compile(r"\s*\[\s*(?:ANKI|(?:S\d+|F|C)(?:\s*[,;]\s*(?:S\d+|F|C))*)\s*\]")
#: Words that point back at what was just said (casefolded): a question holding one and naming
#: no feature of its own is about the thread. "That" is not one: it is as often "the setting
#: that…".
_BACK = frozenset(
    {"it", "its", "this", "these", "those", "they", "them", "their"}
    | {"nó", "này", "đó", "ấy", "chúng"}
)
#: Words that open a question continuing the last ("and the timer?", "còn embeddings thì…?").
_CONTINUES = frozenset(
    {"and", "also", "but", "then", "và", "còn", "vậy", "thế", "nhưng", "rồi"}
)
_WORD = re.compile(r"\w+")
#: A quoted phrase: 'like this', "this", “this”, ‘this’, `this`, «this».
_QUOTED = re.compile(r"(?<!\w)['\"‘’“”`«»]([^'\"‘’“”`«»\n]{3,}?)['\"‘’“”`«»](?!\w)")


@dataclass(frozen=True)
class ThreadFocus:
    """How one question is read with its thread (see the module docstring).

    Attributes:
        follows: It follows the thread (False: a first question, or a new topic).
        context: The thread's words its search leans on (``""`` when it does not follow).
        topics: The features and samples it is about: named in it, else the thread's.
        carried: The passages the last answer cited, to show again (none unless it follows).
        history: The turns the prompt shows, answers cut to the budget.
    """

    follows: bool = False
    context: str = ""
    topics: Topics = field(default_factory=Topics)
    carried: tuple[Passage, ...] = ()
    history: tuple[Turn, ...] = ()

    def lean(self, pool: Pool, named: Topics, *, code: bool = False) -> Pool:
        """``pool`` as a search naming ``named`` makes it: a follow-up's search that names
        nothing stays on the thread's topics (``code``: their code), leaning on its words;
        one that names a feature searches that, as any search does."""
        if not self.follows or named.guides or named.code:
            return replace(pool, named=named.code if code else named.guides)
        return replace(
            pool,
            named=self.topics.code if code else self.topics.guides,
            context=self.context,
            on_topic=True,
        )


class FollowUp:
    """Reads a question with its thread (see the module docstring).

    Args:
        knowledge: The guides' and the code's indexes (the cited passages, how rare a word is).
        topics: Finds what a question names (none: nothing is reserved).
    """

    #: The share of a question's words (weighed by rarity) the last turn must hold for the
    #: question to follow it, when nothing in it points back.
    RELATED: ClassVar[float] = 0.45
    #: The most of a turn's question the history repeats.
    QUESTION_CHARS: ClassVar[int] = 240

    def __init__(
        self, knowledge: KnowledgeBase, topics: Optional[TopicResolver] = None
    ) -> None:
        self._knowledge = knowledge
        self._topics = topics

    def read(
        self,
        question: str,
        history: Sequence[Turn],
        *,
        language: str,
        budget: ContextBudget,
    ) -> ThreadFocus:
        """``question`` read with ``history`` (oldest first), within ``budget``."""
        turns = tuple(history)[-budget.history_turns :] if budget.history_turns else ()
        shown = self._history(question, turns, budget.history_chars)
        own = self._named(question)
        if not turns:
            return ThreadFocus(topics=own, history=shown)
        thread = self._thread_topics(turns)
        # A topic is its guide (a feature without one, its code).
        mine = set(own.guides) or set(own.code)
        theirs = set(thread.guides) if own.guides else set(thread.code)
        if mine - theirs or not self.related(question, turns[-1]):
            return ThreadFocus(topics=own, history=shown)
        carried = self._carried(turns[-1], language, budget.carried)
        context = "\n".join(
            [turn.question for turn in turns]
            + list(dict.fromkeys(p.ref.label for p in carried))
        )
        return ThreadFocus(
            follows=True,
            context=context,
            topics=own if own.guides or own.code else thread,
            carried=carried,
            history=shown,
        )

    def related(self, question: str, turn: Turn) -> bool:
        """Whether ``question`` is about ``turn``: it has no words of its own, it points
        back at it, or enough of its words (weighed by rarity) are the turn's."""
        words = set(self._words(question))
        said = _WORD.findall(question.casefold())
        if not words or _BACK & set(said) or (said and said[0] in _CONTINUES):
            return True
        held = set(self._words(f"{turn.question}\n{turn.answer}"))
        for quoted in _QUOTED.findall(question):
            phrase = set(self._words(quoted))
            if phrase and phrase <= held:
                return True
        total = sum(self._knowledge.rarity(word) for word in words)
        shared = sum(self._knowledge.rarity(word) for word in words & held)
        return total > 0 and shared / total >= self.RELATED

    # --- the thread's topics and sources ---------------------------------------------------
    def _named(self, text: str) -> Topics:
        return self._topics.named(text) if self._topics else Topics()

    def _thread_topics(self, turns: Sequence[Turn]) -> Topics:
        """What the thread is about, newest turn first: what each question named, then
        where the sources its answer cited sit (a guide's key, a code folder)."""
        guides: list[str] = []
        code: list[str] = []
        for turn in reversed(turns):
            named = self._named(turn.question)
            guides += named.guides
            code += named.code
            for passage in self._passages(turn.sources):
                if passage.ref.kind == "code":
                    code.append(passage.ref.key)
                elif passage.ref.kind in ("guide", "sample"):
                    guides.append(passage.ref.key)
        return Topics(_unique(guides), _unique(code))

    def _carried(self, turn: Turn, language: str, most: int) -> tuple[Passage, ...]:
        """At most ``most`` of the passages ``turn``'s answer cited: its code first (the
        pack's guides are searched again with the thread, the code is not), then its guides,
        each in the answer's language where its page has it."""
        found = self._passages(turn.sources, language)
        code = [p for p in found if p.ref.kind == "code"]
        guides = [p for p in found if p.ref.kind in ("guide", "sample")]
        return tuple((code + guides)[: max(0, most)])

    def _passages(self, ids: Sequence[str], language: str = "") -> list[Passage]:
        found = (self._knowledge.passage(pid, language) for pid in ids)
        return [passage for passage in found if passage is not None]

    # --- the history the prompt shows ------------------------------------------------------
    def _history(
        self, question: str, turns: Sequence[Turn], chars: int
    ) -> tuple[Turn, ...]:
        """``turns`` cut to ``chars`` in all: an even share each, what one leaves to the next."""
        if not turns or chars <= 0:
            return ()
        asked = set(self._words(question))
        shown: list[Turn] = []
        room = chars
        for index, turn in enumerate(turns):
            share = room // (len(turns) - index)
            asked_before = turn.question[: self.QUESTION_CHARS]
            answer = self._digest(turn.answer, asked, share - len(asked_before))
            shown.append(Turn(asked_before, answer, turn.in_scope, turn.sources))
            room -= len(asked_before) + len(answer)
        return tuple(shown)

    def _digest(self, answer: str, asked: set[str], chars: int) -> str:
        """``answer`` without markers, within ``chars``: its first line, then the lines that
        share the most rare words with the question, in their own order."""
        lines = [
            line.strip()
            for line in _MARKERS.sub("", answer).splitlines()
            if line.strip()
        ]
        text = "\n".join(lines)
        if chars <= 0 or not lines:
            return ""
        if len(text) <= chars:
            return text
        scores = [
            sum(self._knowledge.rarity(w) for w in set(self._words(line)) & asked)
            for line in lines
        ]
        order = [0, *sorted(range(1, len(lines)), key=lambda i: (-scores[i], i))]
        kept: list[int] = []
        used = 0
        for index in order:
            size = len(lines[index]) + 1
            if used + size > chars:
                continue
            kept.append(index)
            used += size
        if not kept:
            return lines[0][: chars - 1] + "…"
        return "\n".join(lines[i] for i in sorted(kept))

    def _words(self, text: str) -> list[str]:
        """``text``'s content words as typed: folded, Vietnamese syllables meet far too
        often ("đồng bộ" and "hoạt động", "máy" and "mấy")."""
        return self._knowledge.tokenizer.words(text)


def _unique(items: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(item for item in items if item))
