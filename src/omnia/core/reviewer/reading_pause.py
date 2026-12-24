"""The learner reads something over the card: whoever acts on the card by itself waits (pure).

A timer that turns the card over, a microphone that hears an answer, a feature that asks the next
part: each acts on the card without being pressed, and each would act under a panel the learner
opened to read. One of these pauses is built by the :class:`~omnia.core.manager.PluginManager` and
handed to every component (``PluginContext.reading``):

* **who opens something to read** holds the card it is about (:meth:`ReadingPause.hold`) and lets
  go when it is closed (:meth:`ReadingPause.release`); two holders never cut each other short;
* **who acts by itself** asks :meth:`ReadingPause.held` before it does, and is told when that
  changes (:meth:`ReadingPause.subscribe`), to stop what runs and to start again after.

A hold is of ONE card: the next card is never held by what was read on the last one, whatever
order the two are told in.

Main thread only. Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Optional

from omnia.core.components.logs import get_logger

logger = get_logger("reviewer")

#: Told that something is held now (True), or that a hold ended (False).
OnChange = Callable[[bool], None]


class ReadingPause:
    """Which cards are being read over (see the module docstring)."""

    def __init__(self) -> None:
        self._holds: dict[str, int] = {}
        self._subscribers: list[OnChange] = []

    def hold(self, owner: str, card_id: int) -> None:
        """``owner`` shows something to read over ``card_id`` (its hold on another card, if it
        had one, ends)."""
        self._change(lambda: self._holds.update({owner: int(card_id)}))

    def release(self, owner: str) -> None:
        """``owner`` closed what it showed; harmless when it held nothing."""
        self._change(lambda: self._holds.pop(owner, None))

    def held(self, card_id: Optional[int]) -> bool:
        """Whether something is being read over ``card_id`` (None: no card, never)."""
        return card_id is not None and card_id in self._holds.values()

    def subscribe(self, on_change: OnChange) -> Callable[[], None]:
        """Call ``on_change(held)`` whenever the cards held change: ``held`` is False when a hold
        ended, and the subscriber asks :meth:`held` about its own card.

        Returns:
            What takes the subscription back (harmless twice).
        """
        self._subscribers.append(on_change)

        def unsubscribe() -> None:
            if on_change in self._subscribers:
                self._subscribers.remove(on_change)

        return unsubscribe

    def _change(self, apply: Callable[[], object]) -> None:
        before = set(self._holds.values())
        apply()
        after = set(self._holds.values())
        if after == before:
            return
        for tell in list(self._subscribers):
            try:
                tell(bool(after - before))
            # Boundary: one feature failing to stop or start again must not keep the others
            # from it, nor what was opened to read from opening.
            except Exception:
                logger.exception("reviewer: a feature failed on a reading pause")
