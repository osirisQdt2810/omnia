"""How much the model is shown and allowed to write: smaller for a local model than a cloud one.

A local model (omnia-infer on a CPU) reads about 900 new tokens before its first word in the
plan's targets, and a small model loses the thread in a long context; a cloud model reads five
thousand without effort. The two budgets (ADR-047)::

                      local                         cloud
    passages          top 3, ≤ 800 chars each       top 6, ≤ 1,200 chars each
    facts             the features asked about      all of them
    history           1 turn, ≤ 600 chars           2 turns, ≤ 1,200 chars
    input             ≈ 1,600 tokens                ≈ 5,000 tokens
    answer            300 tokens at 0.2             700 tokens at 0.3
    general Anki      off (manual links only)       on, labelled

Tokens are estimated from characters, never counted with a tokenizer (none ships): English
runs about 3.5 characters a token, Vietnamese about 2.5 (its syllables are short and its
diacritics split). An estimate that is a little high is the safe side of a budget.

An endpoint is local when the managed runtime serves it (``runtime = "omnia_infer"``) or its
address is this computer's (``localhost``, ``127.0.0.1``, ``::1``).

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

    passages: int
    passage_chars: int
    history_turns: int
    history_chars: int
    input_tokens: int
    max_tokens: int
    temperature: float
    general_anki: bool
    local: bool

    @classmethod
    def for_endpoint(cls, *, local: bool) -> ContextBudget:
        """The budget for a local or a cloud endpoint."""
        if local:
            return cls(3, 800, 1, 600, 1600, 300, 0.2, False, True)
        return cls(6, 1200, 2, 1200, 5000, 700, 0.3, True, False)

    @staticmethod
    def is_local(config: Mapping[str, Any]) -> bool:
        """Whether a provider's flattened config is served on this computer."""
        if str(config.get("runtime", "") or ""):
            return True
        host = urlsplit(str(config.get("base_url", "") or "")).hostname or ""
        return host.lower() in _LOOPBACK

    @staticmethod
    def tokens(text: str, language: str) -> int:
        """About how many tokens ``text`` is, in ``language``."""
        return int(len(text) / _CHARS_PER_TOKEN.get(language, 3.5)) + 1
