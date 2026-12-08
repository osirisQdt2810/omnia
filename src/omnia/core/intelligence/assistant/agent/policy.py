"""How far one agent run may go: rounds, calls, size, time, and which tools (:class:`AgentPolicy`).

Small local models (omnia-infer's qwen3 on a CPU, an 8,192-token request) are the hard case the
defaults are sized for (ADR-070):

* **rounds**: at most :attr:`AgentPolicy.max_rounds` model calls in all; the last is offered no
  tool, so it must answer from what it has read;
* **calls**: at most :attr:`AgentPolicy.max_calls` tool calls in one round (more are answered
  with an error, not run);
* **size**: one observation is cut to :attr:`AgentPolicy.observation_chars` (three guide
  sections of 1,500 characters fit), one round's to :attr:`AgentPolicy.round_chars`; once the
  conversation is estimated over :attr:`AgentPolicy.input_tokens`, no more tools are offered.
  So the last request is at most about 6,000 + 1,400 tokens (one round's results), and with
  a 500-token answer it fits omnia-infer's 8,192;
* **answer**: one model call may write :meth:`AgentPolicy.answer_tokens`: what is left of the
  model's window after the conversation and :attr:`AgentPolicy.reserve_tokens`, at least
  :attr:`AgentPolicy.min_tokens`, at most the model's own output limit and
  :attr:`AgentPolicy.ceiling_tokens` (a brake on a model that loops). A reasoning model thinks
  inside the same budget: gemma-4-26b on vLLM, asked a three-part question with 500 tokens,
  spent every one of them thinking and wrote no answer (it took 1,600 to 2,000). When the
  window is unknown, it is assumed to be :attr:`AgentPolicy.context_tokens` and the answer
  kept to :attr:`AgentPolicy.max_tokens` (ADR-081). Near the end of a long conversation the
  answer still gets 500, as before;
* **time**: past :attr:`AgentPolicy.timeout_s` seconds, no more tools are offered;
* **tools**: only :attr:`AgentPolicy.allowed_tools` (all registered ones when None).

**The model's window** (:class:`~omnia.core.intelligence.providers.llm.ContextWindow`): the sizes
above are for 8,192 tokens. :meth:`AgentPolicy.within` fits them to the model's real window:
a 4,096-token llama.cpp slot gets 0.43 of the conversation and of each round's results, so
the answer keeps its floor; a 16K or larger window grows the conversation up to twice, never
the results' sizes. Fitting twice to one window changes nothing.

**Earlier turns** (:meth:`AgentPolicy.history_room`, :meth:`AgentPolicy.with_history`): a
conversation that starts with the earlier turns of a chat holds them beyond its input size as
far as the window lets it (after the answer's floor, one round's results and the reserve); on
the assumed 8,192 tokens it cannot, and the caller's first request makes room instead.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, replace
from typing import Optional

from omnia.core.intelligence.providers.llm.context_window import ContextWindow


@dataclass(frozen=True)
class AgentPolicy:
    """The limits of one agent run (see the module docstring)."""

    max_rounds: int = 4
    max_calls: int = 4
    observation_chars: int = 4600
    round_chars: int = 4800
    #: What each observation is cut to when the server refuses a request as too long.
    shrunk_chars: int = 900
    input_tokens: int = 6000
    timeout_s: float = 120.0
    temperature: float = 0.2
    #: The most one model call may write, its thinking included, when the model's window is
    #: unknown (ADR-081).
    max_tokens: int = 3000
    #: The most one call may write whatever its window: a brake on a model that loops.
    ceiling_tokens: int = 8192
    #: The least it may write, however long the conversation.
    min_tokens: int = 500
    #: The context assumed when the model's is unknown, prompt and answer together: the
    #: smallest omnia-infer serves. Every size above is set for it.
    context_tokens: int = 8192
    #: Kept free of the context besides the conversation: the tools' schemas (about 900
    #: tokens for all seven) and the estimate's error.
    reserve_tokens: int = 1000
    allowed_tools: Optional[frozenset[str]] = None
    #: The window this policy was fitted to (:meth:`within`; 0: none).
    window_tokens: int = 0

    def answer_tokens(
        self, prompt_tokens: int, window: Optional[ContextWindow] = None
    ) -> int:
        """What one call may write after a conversation of about ``prompt_tokens``.

        ``window`` is the model's (None or unknown: :attr:`context_tokens` is assumed, and
        the answer kept within [:attr:`min_tokens`, :attr:`max_tokens`], ADR-081). A known
        window gives ``min(window - prompt - reserve, its output limit, ceiling)``, at least
        :attr:`min_tokens`; the model's own output limit wins even over that floor, since the
        server refuses more.
        """
        window = window or ContextWindow()
        context, most = self.context_tokens, self.max_tokens
        if window.known:
            context, most = window.context_tokens, self.ceiling_tokens
        room = context - prompt_tokens - self.reserve_tokens
        tokens = max(self.min_tokens, min(most, room))
        if window.max_output_tokens:
            tokens = min(tokens, window.max_output_tokens)
        return tokens

    def within(self, window: Optional[ContextWindow]) -> AgentPolicy:
        """This policy's sizes fitted to the model's ``window`` (see the module docstring).

        The conversation's size grows and shrinks with the window
        (:meth:`ContextWindow.scale`, taking :attr:`reserve_tokens` off both); each
        observation's and each round's size only shrink. Unknown: this policy, unchanged.
        """
        window = window or ContextWindow()
        if not window.known or window.context_tokens == self.window_tokens:
            return self
        scale = window.scale(self.context_tokens, self.reserve_tokens)
        if scale == 1.0:
            return self
        cut = min(1.0, scale)
        return replace(
            self,
            input_tokens=int(self.input_tokens * scale),
            observation_chars=int(self.observation_chars * cut),
            round_chars=int(self.round_chars * cut),
            window_tokens=window.context_tokens,
        )

    def history_room(self, window: Optional[ContextWindow] = None) -> int:
        """How many tokens of earlier turns a conversation may hold beyond
        :attr:`input_tokens` (see the module docstring): 0 when the window has no room past
        the answer's floor, one round's results and the reserve."""
        window = window or ContextWindow()
        context = window.context_tokens if window.known else self.context_tokens
        round_tokens = int(self.round_chars / 3.5)
        spare = context - self.reserve_tokens - self.min_tokens - round_tokens
        return max(0, spare - self.input_tokens)

    def with_history(
        self, tokens: int, window: Optional[ContextWindow] = None
    ) -> AgentPolicy:
        """This policy for a conversation that starts with ``tokens`` of earlier turns: its
        input size grows by them, at most by :meth:`history_room`."""
        grown = min(max(0, tokens), self.history_room(window))
        return replace(self, input_tokens=self.input_tokens + grown) if grown else self

    def allows(self, name: str) -> bool:
        """Whether the tool called ``name`` may be offered and run."""
        return self.allowed_tools is None or name in self.allowed_tools

    def offered(self, names: Collection[str]) -> tuple[str, ...]:
        """The ones of ``names`` that may be offered, in their order."""
        return tuple(name for name in names if self.allows(name))
