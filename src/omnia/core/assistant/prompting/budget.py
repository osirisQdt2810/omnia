"""How much the model is shown and allowed to write: the same for every model (ADR-058).

ADR-047 gave a local model (omnia-infer on a CPU) a smaller budget than a cloud one, and no
general-Anki paragraph. ADR-058 drops the split: every model reads the same context and may
answer the same way, so an answer does not change in kind with where the model runs. The one
budget::

    passages          top 4, ≤ 1,000 chars each
    facts             the features the question or its collection facts are about
    collection        ≤ 2,000 chars of the learner's collection (when shared)
    history           2 turns, ≤ 1,000 chars
    input             ≈ 3,600 tokens
    answer            500 tokens at 0.2
    general Anki      a labelled [ANKI] paragraph, for a question about Anki

Tokens are estimated from characters, never counted with a tokenizer (none ships): English
runs about 3.5 characters a token, Vietnamese about 2.5 (its syllables are short and its
diacritics split). An estimate that is a little high is the safe side of a budget.

:meth:`ContextBudget.is_local` still says whether an endpoint runs on this computer: the pane
uses it to say a local model may take a moment to start, and nothing else.

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

_LOOPBACK = frozenset({"localhost", "127.0.0.1", "::1", "0.0.0.0"})
#: Characters per token, by language; anything else reads as English.
_CHARS_PER_TOKEN = {"en": 3.5, "vi": 2.5}


@dataclass(frozen=True)
class ContextBudget:
    """What one answer may use (see the module docstring)."""

    passages: int = 4
    passage_chars: int = 1000
    history_turns: int = 2
    history_chars: int = 1000
    collection_chars: int = 2000
    input_tokens: int = 3600
    max_tokens: int = 500
    temperature: float = 0.2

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
    def tokens(text: str, language: str) -> int:
        """About how many tokens ``text`` is, in ``language``."""
        return int(len(text) / _CHARS_PER_TOKEN.get(language, 3.5)) + 1
