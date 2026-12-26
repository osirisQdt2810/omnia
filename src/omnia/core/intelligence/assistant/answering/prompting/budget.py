"""How much the model is shown and allowed to write: the same for every model (ADR-058).

ADR-047 gave a local model (omnia-infer on a CPU) a smaller budget than a cloud one, and no
general-Anki paragraph. ADR-058 drops the split: every model reads the same context and may
answer the same way, so an answer does not change in kind with where the model runs. The one
budget::

    passages          7 from the guides, ≤ 1,500 chars each (each named guide's best piece
                      first), 2-5 of code, 2 card templates and 2 notes when asked about;
                      ≤ 16 sources in all (ADR-069)
    facts             the features the question or its collection facts are about
    collection        ≤ 2,000 chars of the learner's collection (when shared)
    history           the conversation's earlier turns, as chat messages, verbatim: up to
                      40% of the model's window after the system prompt and the tool
                      schemas, the oldest turns dropped first (:meth:`history_tokens`)
    carried           up to 3 passages the last answer cited, on what the question's search
                      query names
    input             ≈ 6,000 tokens
    answer            500 tokens at 0.2
    general Anki      a labelled [ANKI] paragraph, for a question about Anki

**Sized to the smallest context Omnia's own runtime serves**: omnia-infer 0.5 gives a request
8,192 tokens, prompt and answer together; 6,000 in and 500 out leave room for the estimate's
error. A cloud model's context is far larger. The input used to be 3,600: with the learner's
setup and collection shared, a Vietnamese question then kept ONE passage of four, and the answer
was written from a page that did not hold it (ADR-069).

Tokens are estimated from characters, never counted with a tokenizer (none ships): English
runs about 3.5 characters a token, Vietnamese about 2.5 (its syllables are short and its
diacritics split). **Each line at its own rate**: a prompt to a Vietnamese learner is still mostly
English (the rules, the facts, English guides, the collection), and estimating all of it at the
Vietnamese rate made a 2,650-token prompt read as 4,000. A line carrying Vietnamese accents is
counted as Vietnamese, any other as English. An estimate that is a little high is the safe side
of a budget.

**The agent's pack** (:meth:`ContextBudget.agent`, ADR-070) is smaller: 4 guide passages, no
code, template or note passage and no collection facts (its tools read the decks), about 3,200
tokens; the carried passages and the history are the same as the one call's. The agent reads
the rest with its tools, and their results share the request: 6,000 tokens in all
(``AgentPolicy.input_tokens``) leave room for three rounds of results within omnia-infer's 8,192.

**An answer from the model's own knowledge** (:meth:`ContextBudget.own_knowledge`, ADR-146): a
question about a language, or about the card on the screen, looks up no guide and no code, and
is sent no facts sheet, setup or collection facts. What it may hold is the card (or the
learner's notes that match), so a source may be long, and the answer may be: comparing five
synonyms with examples takes more than 500 tokens, and a reading lesson is 4,000 by itself.
5,600 in and 1,500 out, what 8,192 tokens hold.

**Fitted to the model's window** (:meth:`ContextBudget.within`): the numbers above are for
8,192 tokens, the window assumed when a model's own is unknown. A known window scales the input
budget like the agent's policy (``ContextWindow.scale``, 1,000 tokens kept free on both sides):
a 4,096-token llama.cpp slot keeps 0.43 of it, so the 500-token answer still fits after the
prompt; a larger window grows it, at most twice. Only the room grows: the number and size of
passages stay as above.

**The history beside the pack** (:meth:`ContextBudget.pack_tokens`): the earlier turns go first
(a follow-up is read with them), so on a small window the pack gives way: it keeps its input
while the request has :meth:`ContextBudget.room` for both, and shrinks by what is over. On the
assumed 8,192 tokens a long history leaves the one call about 4,200 tokens of pack; a large
window holds both whole. The agent's room is its own (``AgentPolicy.history_room``): what the
window holds beyond the tools' rounds.

:meth:`ContextBudget.is_local` still says whether an endpoint runs on this computer: the pane
uses it to say a local model may take a moment to start, and nothing else.

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any
from urllib.parse import urlsplit

from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import fold
from omnia.core.intelligence.providers.llm.context_window import ContextWindow

_LOOPBACK = frozenset({"localhost", "127.0.0.1", "::1", "0.0.0.0"})
#: Characters per token, by language.
_CHARS_PER_TOKEN = {"en": 3.5, "vi": 2.5}


@dataclass(frozen=True)
class ContextBudget:
    """What one answer may use (see the module docstring)."""

    passages: int = 7
    #: The most shown of the card on the screen a question is about (its other sources:
    #: :attr:`passage_chars`): a whole vocabulary note, beside guide passages.
    card_chars: int = 6000
    passage_chars: int = 1500
    #: Every source the prompt may hold, of every kind (the input budget trims it first).
    sources: int = 16
    #: The share of the model's window the conversation's earlier turns may take, after the
    #: system prompt and the tool schemas (:meth:`history_tokens`).
    history_share: float = 0.4
    #: The passages the last answer cited, shown again when the question is on their topic.
    carried: int = 3
    collection_chars: int = 2000
    input_tokens: int = 6000
    max_tokens: int = 500
    temperature: float = 0.2
    #: The context a request gets on Omnia's own runtime (omnia-infer 0.5), prompt and answer:
    #: what the sizes here are set for, and what is assumed when a model's window is unknown.
    context_tokens: int = 8192
    #: Kept free of any window besides the prompt and the answer (the estimate's error).
    reserve_tokens: int = 1000
    #: Code passages for a question naming no feature, and the most for one naming several.
    code_passages: int = 2
    max_code_passages: int = 5
    #: The learner's card templates and notes are picked as passages (the agent reads them
    #: with its tools instead).
    card_sources: bool = True
    #: The facts sheet and the learner's setup are sent.
    facts: bool = True
    #: The model's own window once :meth:`within` fitted this budget to it (0: unknown, and
    #: :attr:`context_tokens` is assumed).
    window_tokens: int = 0
    #: The most input (the pack and the history) a request may hold (0: :meth:`room` reads it
    #: off the window). The agent sets its own: its tools' results need room too.
    room_tokens: int = 0

    @classmethod
    def agent(cls) -> ContextBudget:
        """The agent's pack: a few guide passages; its tools read the rest (ADR-070)."""
        return cls(
            passages=4,
            card_chars=4000,
            sources=6,
            input_tokens=3200,
            code_passages=0,
            max_code_passages=0,
            card_sources=False,
            collection_chars=0,
        )

    @classmethod
    def own_knowledge(cls) -> ContextBudget:
        """What an answer from the model's own knowledge is shown: the card on the screen or
        the learner's matching notes, and nothing of Omnia's (ADR-146)."""
        return cls(
            passages=0,
            passage_chars=6000,
            card_chars=20_000,
            sources=6,
            carried=0,
            collection_chars=0,
            input_tokens=5600,
            max_tokens=1500,
            code_passages=0,
            max_code_passages=0,
            facts=False,
        )

    def within(self, window: ContextWindow) -> ContextBudget:
        """This budget with its input fitted to the model's ``window`` (unknown: unchanged)."""
        if not window.known:
            return self
        scale = window.scale(self.context_tokens, self.reserve_tokens)
        if scale == 1.0 and window.context_tokens == self.context_tokens:
            return self
        return replace(
            self,
            input_tokens=int(self.input_tokens * scale),
            card_chars=int(self.card_chars * min(1.0, scale)),
            # A long answer takes its share of a small window too, never under a short one's.
            max_tokens=min(
                self.max_tokens,
                max(ContextBudget.max_tokens, int(self.max_tokens * scale)),
            ),
            window_tokens=window.context_tokens,
        )

    def history_tokens(self, system_tokens: int) -> int:
        """The most the conversation's earlier turns may take: :attr:`history_share` of the
        window after the system prompt (``system_tokens``) and :attr:`reserve_tokens`.
        """
        window = self.window_tokens or self.context_tokens
        room = window - system_tokens - self.reserve_tokens
        return max(0, int(self.history_share * room))

    def room(self) -> int:
        """The most input a request may hold, its history included: :attr:`room_tokens` when
        set, else what the window leaves after the answer and the reserve (never less than
        :attr:`input_tokens`)."""
        if self.room_tokens:
            return self.room_tokens
        window = self.window_tokens or self.context_tokens
        return max(self.input_tokens, window - self.reserve_tokens - self.max_tokens)

    def pack_tokens(self, history_tokens: int) -> int:
        """What the system prompt, the pack and the question may take beside
        ``history_tokens`` of earlier turns: :attr:`input_tokens`, less what of the two the
        :meth:`room` cannot hold (the pack gives way, the history stays)."""
        over = max(0, self.input_tokens + history_tokens - self.room())
        return max(0, self.input_tokens - over)

    @staticmethod
    def is_local(config: Mapping[str, Any]) -> bool:
        """Whether a provider's flattened config is served on this computer.

        A managed runtime (``runtime = "omnia_infer"``) or this computer's address
        (``localhost``, ``127.0.0.1``, ``::1``).
        """
        if str(config.get("runtime", "") or ""):
            return True
        host = urlsplit(str(config.get("base_url", "") or "")).hostname or ""
        return host.lower() in _LOOPBACK

    @staticmethod
    def tokens(text: str) -> int:
        """About how many tokens ``text`` is: each line at its own language's rate."""
        total = 0.0
        for line in text.splitlines(keepends=True):
            language = "vi" if fold(line) != line else "en"
            total += len(line) / _CHARS_PER_TOKEN[language]
        return int(total) + 1
