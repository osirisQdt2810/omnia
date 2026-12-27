"""One feature's messages with the scene on screen: :class:`SceneLink`.

The page asks through the web injector's router (``omnia:<feature>:<op>``) and names its card; it
hears ``window.omniaScene.take({type, …})``. Types and keys are a template contract: append-only.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any, Optional

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.scope import FeatureScope


class SceneLink:
    """Reads who asks, and answers the page.

    Args:
        scope: Where the feature is on.
    """

    def __init__(self, scope: FeatureScope) -> None:
        self._scope = scope

    def card(self, data: Mapping[str, Any], context: Any) -> Optional[Any]:
        """The card on screen when the message is from its page in the reviewer and the feature
        is on for it; else None: Card Layout and the Browser draw the same template."""
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        card = getattr(reviewer, "card", None)
        if reviewer is None or context is not reviewer or card is None:
            return None
        if str(data.get("card_id", "")) != str(int(card.id)):
            return None
        return card if self.entry(card) is not None else None

    def entry(self, card: Any) -> Optional[Any]:
        """The feature's settings on ``card``'s note type; None: it is off there."""
        return self._scope.entries.get(anki_compat.card_note_type_name(card))

    @staticmethod
    def shows(card_id: int) -> bool:
        """Whether ``card_id`` is still the card on screen."""
        return getattr(anki_compat.current_card(), "id", None) == card_id

    @staticmethod
    def tell(kind: str, **values: Any) -> None:
        """Hand the page one message (nothing when it does not listen)."""
        message = json.dumps({"type": kind, **values})
        anki_compat.reviewer_eval(
            'if (window.omniaScene && typeof window.omniaScene.take === "function") '
            f"{{ window.omniaScene.take({message}); }}"
        )
