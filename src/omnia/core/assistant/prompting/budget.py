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
    history           2 turns, ≤ 1,000 chars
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

:meth:`ContextBudget.is_local` still says whether an endpoint runs on this computer: the pane
uses it to say a local model may take a moment to start, and nothing else.

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from omnia.core.assistant.retrieval.tokenizer import fold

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
    collection_chars: int = 2000
    input_tokens: int = 6000
    max_tokens: int = 500
    temperature: float = 0.2
    #: The context a request gets on Omnia's own runtime (omnia-infer 0.5), prompt and answer.
    context_tokens: int = 8192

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
