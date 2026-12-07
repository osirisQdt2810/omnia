"""How many items a field's chunk may hold (:class:`FieldBudget`), shared across dispatch workers."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass


class FieldBudget:
    """Chooses how many notes one call may carry, per field, and learns from the answers.

    Two things shrink K. An OUTPUT BUDGET: a chunk asks for one answer per item in a single
    completion, so K items must fit in one output cap — start from a pessimistic per-item
    estimate and refine it from what the field's answers actually cost. And a HALVING: once a
    field's chunk has come back unusable, that field keeps the smaller size for the rest of the
    run, which is what makes "truncation → smaller K" durable instead of a per-call coin flip.

    The estimate only ever grows (so K only ever shrinks): a heuristic that could grow K again
    on one short answer would oscillate for the rest of a long batch. Nothing is PERSISTED —
    a stored heuristic is config drift with no UI to explain or reset it.

    Read on the driver thread at plan time and written from a dispatch worker at call time,
    hence the lock. Cheap: two dict operations per chunk.
    """

    # What one item's answer is assumed to cost before this run has seen one. Deliberately
    # generous — the cost of guessing high is a smaller first chunk, the cost of guessing low is
    # a truncated answer and a wasted call.
    _FIRST_ITEM_TOKENS = 512
    # A floor, so a field whose answers are one word does not compute a K of several hundred.
    _MIN_ITEM_TOKENS = 128

    def __init__(self, requested: int, *, output_tokens: int) -> None:
        self._requested = max(1, int(requested))
        self.output_tokens = max(1, int(output_tokens))
        self._lock = threading.Lock()
        self._per_item: dict[tuple[str, ...], int] = {}
        self._ceiling: dict[tuple[str, ...], int] = {}

    def size_for(self, key: tuple[str, ...]) -> int:
        """How many notes a chunk of ``key`` may carry right now (at least 1)."""
        with self._lock:
            per_item = self._per_item.get(key, self._FIRST_ITEM_TOKENS)
            ceiling = self._ceiling.get(key, self._requested)
        return max(1, min(self._requested, ceiling, self.output_tokens // per_item))

    def tokens_for(self, key: tuple[str, ...], items: int) -> int:
        """The ``max_tokens`` ONE chunk of ``items`` asks for: the per-item estimate times K.

        A chunk MUST send a cap, and the solo path deliberately does not. The difference is not
        an oversight, it is the difference between the two requests. A solo call produces one
        answer, and the provider's own ceiling is a reasonable bound for it; a chunk produces K
        answers inside one completion, where the provider's ceiling is shared between them and
        the K+1'th token is the one that silently cuts the last item in half. Sending a cap the
        chunk's own size implies turns that from a property of the provider's defaults into a
        stated contract: this many items, this much room each. When the answers do not fit, the
        reply truncates, :func:`parse_batch_items` refuses it, and the ladder halves — every time
        and on every provider, instead of whenever a vendor default happens to be tight.

        A FLAT cap (what this used to send) makes the same request cost a different amount of
        room per item depending on how many items it carries, so the same field truncates at K=10
        and not at K=5 for reasons nothing here can see.
        """
        with self._lock:
            per_item = self._per_item.get(key, self._FIRST_ITEM_TOKENS)
        return max(1, min(self.output_tokens, per_item * max(1, int(items))))

    def observe(self, key: tuple[str, ...], longest_chars: int) -> None:
        """Record the longest answer ``key`` has produced, in characters.

        Converted at the usual four-characters-per-token rule of thumb, with half again on top:
        the estimate has to cover the NEXT answer, not the last one, and under-estimating costs
        a truncated chunk.
        """
        estimate = max(int(longest_chars / 4 * 1.5), self._MIN_ITEM_TOKENS)
        with self._lock:
            self._per_item[key] = max(self._per_item.get(key, 0), estimate)

    def unusable(self, key: tuple[str, ...], size: int) -> None:
        """Record that a chunk of ``key`` came back unreadable, and shrink accordingly.

        Two things move together, because an unusable answer is evidence about both: the field
        keeps chunks of at most ``size`` for the rest of the run, AND its per-item estimate
        doubles. Capping the size alone would be pointless now that the output cap is
        proportional to K (:meth:`tokens_for`) — half the items asking for half the tokens gives
        each item exactly the room that just failed, so the retry would truncate identically. The
        commonest cause of an unreadable reply IS truncation, and the answer to truncation is
        more room per item, not merely fewer items.
        """
        with self._lock:
            self._ceiling[key] = min(
                self._ceiling.get(key, self._requested), max(1, int(size))
            )
            per_item = self._per_item.get(key, self._FIRST_ITEM_TOKENS)
            self._per_item[key] = min(self.output_tokens, per_item * 2)
