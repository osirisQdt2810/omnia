"""A feature's on/off switch for one card template, offered to whoever draws one on the card.

A feature that runs per note type and card (:class:`~.resolver.NoteTypeSettings`) is switched on
or off for a card in its settings. A card that shows that switch on itself must show the same
one, and change the same stored value, without importing the feature (ADR-019). So the feature
publishes a :class:`CardSwitch` while it runs (:meth:`CardSwitch.publish`) and the card's owner
finds it by the feature's id (:meth:`CardSwitch.of`); None: the feature is off altogether.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, ClassVar, Optional

from omnia.core.components.config.note_types.overrides import OVERRIDES_KEY
from omnia.core.components.config.note_types.resolver import NoteTypeSettings
from omnia.core.components.services import lookup, provide, revoke


class CardSwitch:
    """Whether one feature runs on a card, and the way to change it.

    Args:
        owner: The feature's id, whose section holds the switch.
        settings: The feature's settings per note type and card, read again in place.
        config: The config repository (``update_section``).
        is_on: Whether the feature acts on a card now, when more than its stored switch decides
            (a session pause); by default the stored switch.
        on_set: Called with ``(card, on)`` once the switch is stored, to start or stop on the
            card on screen.
    """

    PREFIX: ClassVar[str] = "card_switch."

    def __init__(
        self,
        owner: str,
        settings: NoteTypeSettings[Any],
        config: Any,
        *,
        is_on: Optional[Callable[[Any], bool]] = None,
        on_set: Callable[[Any, bool], None] = lambda _card, _on: None,
    ) -> None:
        self._owner = owner
        self._settings = settings
        self._config = config
        self._is_on = is_on or settings.enabled_on
        self._on_set = on_set

    def is_on(self, card: Any) -> bool:
        """Whether the feature acts on ``card`` now."""
        return bool(self._is_on(card))

    def set_on(self, card: Any, on: bool) -> bool:
        """Switch the feature ``on`` or off for ``card``'s template, as its settings would.

        Returns:
            Whether the feature acts on ``card`` afterwards.
        """
        stored = self._settings.switched(card, on)
        if stored is not None:
            self._config.update_section(self._owner, {OVERRIDES_KEY: stored})
            self._settings.adopt(stored)
        self._on_set(card, on)
        return self.is_on(card)

    # --- the service --------------------------------------------------------------------
    def publish(self) -> None:
        """Offer the switch while the feature runs."""
        provide(self.PREFIX + self._owner, self)

    @classmethod
    def withdraw(cls, owner: str) -> None:
        """Take ``owner``'s switch back; harmless when none was offered."""
        revoke(cls.PREFIX + owner)

    @classmethod
    def of(cls, owner: str) -> Optional[CardSwitch]:
        """``owner``'s switch, or None: the feature is off altogether."""
        found = lookup(cls.PREFIX + owner)
        return found if isinstance(found, CardSwitch) else None
