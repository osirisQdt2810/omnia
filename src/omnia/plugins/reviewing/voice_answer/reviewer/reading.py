"""Voice Answer while the learner reads something over the card (:class:`ReadingRest`, pure).

Nothing is listened for, asked or moved on while a panel is open over the card (the core
:class:`~omnia.core.reviewer.reading_pause.ReadingPause`) and, on the back, while the Pronunciation
check is. One place decides, so closing one of the two never starts the back under the other:

* the question's hands-free take is dropped, and listens again after (never a recording the
  learner started by hand, nor an answer already heard);
* the back pauses, and goes on from its audio after;
* a lent answer's turn is dropped, and asked again after (:class:`~..listening.lent.LentAnswers`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from omnia.core.reviewer.reading_pause import ReadingPause


class ReadingRest:
    """Rests Voice Answer's three listeners while something is read (see the module docstring).

    Args:
        reading: What is being read over a card.
        current_card: The card on screen, or None.
    """

    def __init__(self, reading: ReadingPause, current_card: Callable[[], Any]) -> None:
        self._reading = reading
        self._current_card = current_card
        self._check_open = False
        # The question's take and the lent answers (``rest`` / ``resume``), and the back's take
        # (``pause`` / ``resume``), once it is started.
        self._listeners: tuple[Any, ...] = ()
        self._back: Any = None
        self._unsubscribe: Callable[[], None] = lambda: None

    def held(self, card: Any) -> bool:
        """Whether something is being read over ``card``."""
        return self._reading.held(getattr(card, "id", None))

    def start(self, *, question: Any, back: Any, lent: Any) -> None:
        """Rest these from now on, a pause already on included.

        Args:
            question: The question's take (``rest`` / ``resume``).
            back: The back's take (``pause`` / ``resume``).
            lent: The lent answers (``rest`` / ``resume``).
        """
        self._listeners, self._back = (question, lent), back
        self._unsubscribe = self._reading.subscribe(self._changed)
        if self.held(self._current_card()):
            self._changed(True)

    def stop(self) -> None:
        """Rest them no more (the feature is switched off)."""
        self._unsubscribe()
        self._listeners, self._back = (), None

    def check_panel(self, is_open: bool) -> None:
        """The Pronunciation check's panel opened or closed."""
        self._check_open = is_open
        self._settle_back()

    def _changed(self, _held: bool) -> None:
        self._settle_back()
        held = self.held(self._current_card())
        for listener in self._listeners:
            if held:
                listener.rest()
            else:
                listener.resume()

    def _settle_back(self) -> None:
        if self._back is None:
            return
        if self._check_open or self.held(self._current_card()):
            self._back.pause()
        else:
            self._back.resume()
