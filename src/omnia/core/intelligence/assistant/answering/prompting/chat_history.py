"""The conversation's earlier turns as chat messages, fitted to a token budget (:class:`ChatHistory`).

A chat model is sent the conversation the way real chat systems send it: the rules, then each
earlier turn as the learner's message and the Assistant's answer, then the new question with
its sources. Each turn is sent **verbatim** — the question as kept (redacted), the audited
answer as shown — with two exceptions, the same for every turn:

* the answer's citation markers are taken out (``[S3]``, ``[S1, F]``, ``[ANKI]``): they named
  that turn's sources, and a model shown an old ``[S1]`` beside this question's ``S1`` mixes them;
* an answer with no text (the model failed, the sources did not say) reads
  :attr:`ChatHistory.NO_ANSWER`, so the messages still alternate learner, Assistant (some chat
  templates refuse anything else).

Only in-scope turns are sent (``Turn.in_scope``): a refusal never seeds the next question.

**Over the budget, the oldest turns go first.** A newest turn that alone is over it keeps its
question and the start of its answer, cut at a line where it can be.

Pure: stdlib only.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from typing import ClassVar

from omnia.core.intelligence.assistant.answering.prompting.budget import ContextBudget
from omnia.core.intelligence.assistant.answering.prompting.conversation import Turn
from omnia.core.intelligence.providers.llm.chat import ChatMessage

#: A marker group of an earlier answer (``[S3]``, ``[S1, F]``, ``[ANKI]``), with the space
#: before it, and those between it and punctuation.
_MARKERS = re.compile(
    r"\s*\[\s*(?:ANKI|(?:S\d+|F|C)(?:\s*[,;]\s*(?:S\d+|F|C))*)\s*\]"
    r"(?:[ \u00a0\u202f]+(?=[.,;:!?)]))?"
)


class ChatHistory:
    """Fits earlier turns to a budget as chat messages (see the module docstring).

    Args:
        estimate: About how many tokens a text is (``ContextBudget.tokens`` by default).
    """

    #: What an answer with no text reads as.
    NO_ANSWER: ClassVar[str] = "(no answer)"
    #: Said where a cut answer ends.
    CUT: ClassVar[str] = "\n…"
    #: The least of an answer worth keeping when the newest turn is cut, in characters.
    MIN_ANSWER: ClassVar[int] = 200

    def __init__(self, estimate: Callable[[str], int] = ContextBudget.tokens) -> None:
        self._estimate = estimate

    def fit(self, turns: Sequence[Turn], tokens: int) -> tuple[ChatMessage, ...]:
        """``turns`` (oldest first) as messages within about ``tokens``, oldest dropped first."""
        pairs = [self._pair(turn) for turn in turns if turn.in_scope]
        kept: list[tuple[ChatMessage, ChatMessage]] = []
        used = 0
        for pair in reversed(pairs):
            size = self.tokens(pair)
            if used + size > tokens:
                if not kept:
                    cut = self._cut(pair, tokens)
                    kept = [cut] if cut is not None else []
                break
            kept.append(pair)
            used += size
        return tuple(message for pair in reversed(kept) for message in pair)

    def tokens(self, messages: Sequence[ChatMessage]) -> int:
        """About how many tokens ``messages`` are (0 for none)."""
        return sum(self._estimate(message.content) for message in messages)

    @classmethod
    def answer(cls, turn: Turn) -> str:
        """``turn``'s answer as it is sent: its markers taken out, or :attr:`NO_ANSWER`."""
        text = _MARKERS.sub("", turn.answer).strip()
        return text or cls.NO_ANSWER

    # --- helpers ----------------------------------------------------------------------------
    def _pair(self, turn: Turn) -> tuple[ChatMessage, ChatMessage]:
        return ChatMessage.user(turn.question), ChatMessage.assistant(self.answer(turn))

    def _cut(
        self, pair: tuple[ChatMessage, ChatMessage], tokens: int
    ) -> tuple[ChatMessage, ChatMessage] | None:
        """The newest turn alone, its answer cut to fit ``tokens`` (None: not even that)."""
        question, answer = pair
        room = tokens - self._estimate(question.content) - self._estimate(self.CUT)
        if room <= 0:
            return None
        text = answer.content
        # Characters per token run 2.5-3.5: start from the generous end and shorten.
        keep = min(len(text), int(room * 3.5))
        while keep >= self.MIN_ANSWER and self._estimate(text[:keep]) > room:
            keep = int(keep * 0.9)
        if keep < self.MIN_ANSWER:
            return None
        line = text.rfind("\n", 0, keep)
        head = text[: line if line >= self.MIN_ANSWER else keep].rstrip()
        return question, ChatMessage.assistant(head + self.CUT)
