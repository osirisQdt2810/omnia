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
    history           2 turns, ≤ 1,000 chars (a long answer cut to the lines the next
                      question is about, :mod:`..follow_up`)
    carried           a follow-up shows again up to 3 passages the last answer cited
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
tokens; a follow-up's carried passages and the history are the same as the one call's. The agent reads the rest with its tools, and
their results share the request: 6,000 tokens in all (``AgentPolicy.input_tokens``) leave room
for three rounds of results within omnia-infer's 8,192.

**Fitted to the model's window** (:meth:`ContextBudget.within`): the numbers above are for
8,192 tokens, the window assumed when a model's own is unknown. A known window scales the input
budget like the agent's policy (``ContextWindow.scale``, 1,000 tokens kept free on both sides):
a 4,096-token llama.cpp slot keeps 0.43 of it, so the 500-token answer still fits after the
prompt; a larger window grows it, at most twice. Only the room grows: the number and size of
passages stay as above.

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
    passage_chars: int = 1500
    #: Every source the prompt may hold, of every kind (the input budget trims it first).
    sources: int = 16
    history_turns: int = 2
    history_chars: int = 1000
    #: The passages the last answer cited, shown again with a follow-up (:mod:`..follow_up`).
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

    @classmethod
    def agent(cls) -> ContextBudget:
        """The agent's pack: a few guide passages; its tools read the rest (ADR-070)."""
        return cls(
            passages=4,
            sources=6,
            input_tokens=3200,
            code_passages=0,
            max_code_passages=0,
            card_sources=False,
            collection_chars=0,
        )

    def within(self, window: ContextWindow) -> ContextBudget:
        """This budget with its input fitted to the model's ``window`` (unknown: unchanged)."""
        scale = window.scale(self.context_tokens, self.reserve_tokens)
        if scale == 1.0:
            return self
        return replace(self, input_tokens=int(self.input_tokens * scale))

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
