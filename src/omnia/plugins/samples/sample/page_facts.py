"""What a card's page is told before its own scripts run: :class:`PageFacts`.

A sample feature's settings reach a card as one global of the page, prepended to both review sides
through ``card_will_show`` (as ``window.omniaCard`` is). The page lives on from card to card, so the
first other card after one takes the value away again. Several features may each tell a part of one
global (``window.omniaMovie.player``); none knows the others.

What a page reads is a template contract: keys are append-only, never renamed. A phone, where nothing
is prepended, runs on the card's own defaults.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.reviewer.card_facts import REVIEW_KINDS
from omnia.core.system import anki_compat

logger = get_logger("sample_library")

#: ``(note type name)``: what its cards are told, or None: nothing.
FactsOf = Callable[[str], Optional[Mapping[str, Any]]]
#: ``(card)``: what this very card is told beside that (how it was answered before).
CardFactsOf = Callable[[Any], Mapping[str, Any]]


class PageFacts:
    """Tells the page of each review card what a feature wants it to know.

    Args:
        variable: The page's global, a name on ``window``.
        facts_of: What the cards of a note type are told.
        part: The key of the global that is this feature's; ``""``: all of it.
        of_card: What one card is told beside its note type's; asked only where that is told.
    """

    def __init__(
        self,
        variable: str,
        facts_of: FactsOf,
        part: str = "",
        of_card: Optional[CardFactsOf] = None,
    ) -> None:
        self._variable = variable
        self._facts_of = facts_of
        self._part = part
        self._of_card = of_card
        #: Whether the page may still hold what this feature told it.
        self._told = False

    def install(self) -> None:
        """Tell every card shown from now on."""
        anki_compat.subscribe_hook("card_will_show", self._on_card_will_show)

    def uninstall(self) -> None:
        """Tell no more; safe when not installed."""
        anki_compat.unsubscribe_hook("card_will_show", self._on_card_will_show)

    def _on_card_will_show(self, text: str, card: Any, kind: str) -> str:
        """Prepend the facts to a review side they are for, and take them off the next one."""
        if kind not in REVIEW_KINDS or card is None:
            return text
        # A filter: Anki drops one that raises, and the card would be drawn without the others'.
        try:
            facts = self._facts_of(anki_compat.card_note_type_name(card))
            if facts is not None and self._of_card is not None:
                facts = {**facts, **self._of_card(card)}
        except Exception:
            logger.exception("%s: could not read the card on screen", self._variable)
            return text
        if facts is None and not self._told:
            return text
        self._told = facts is not None
        return f"<script>{self._statement(facts)}</script>" + text

    def _statement(self, facts: Optional[Mapping[str, Any]]) -> str:
        # "</" would end the script early.
        value = json.dumps(facts if facts is None else dict(facts)).replace(
            "</", "<\\/"
        )
        name = f"window.{self._variable}"
        if self._part:
            return f"({name} = {name} || {{}}).{self._part} = {value};"
        return f"{name} = {value};"
