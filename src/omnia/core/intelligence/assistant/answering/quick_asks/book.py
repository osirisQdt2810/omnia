"""The learner's quick asks, kept in ``[assistant]`` (:class:`QuickAskBook`, synced).

* ``quick_asks``: the list, in the order its chips are drawn. An edit is merged onto what is
  stored, by id (ADR-010): a key a newer Omnia wrote into an ask, and an ask it cannot read, stay.
* ``quick_asks_shipped``: the ids of every ask a sample has ever added. One is added once, so an
  ask the learner rewrote stays rewritten, and one they deleted stays deleted, whatever the
  sample's next version ships.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import secrets
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any, ClassVar

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.answering.quick_asks.question import (
    AskScope,
    QuickAsk,
)

logger = get_logger("assistant")


class QuickAskBook:
    """Reads and writes the learner's quick asks (see the module docstring).

    Args:
        repo: The config repository.
    """

    SECTION: ClassVar[str] = "assistant"
    #: Persisted key names (ADR-010: never renamed).
    ASKS: ClassVar[str] = "quick_asks"
    SHIPPED: ClassVar[str] = "quick_asks_shipped"
    #: The longest question kept: what the scope guard reads whole.
    TEXT_CHARS: ClassVar[int] = 1000
    NAME_CHARS: ClassVar[int] = 80

    def __init__(self, repo: Any) -> None:
        self._repo = repo

    def all(self) -> list[QuickAsk]:
        """Every ask that can be read, in order."""
        read = (QuickAsk.from_value(raw) for raw in self._stored(self.ASKS))
        return [ask for ask in read if ask is not None]

    def find(self, ask_id: str) -> QuickAsk | None:
        """The ask with ``ask_id``, or None."""
        return next((ask for ask in self.all() if ask.id == ask_id), None)

    def save(self, posted: Sequence[Mapping[str, Any]]) -> list[QuickAsk]:
        """Store the list as the editor posted it, and return it as stored.

        One with no question in it yet is left out; one without a known id gets one of its
        own; a name left as it was shown keeps both its languages.
        """
        before = {
            raw["id"]: raw
            for raw in self._stored(self.ASKS)
            if isinstance(raw, Mapping) and isinstance(raw.get("id"), str)
        }
        kept: list[Any] = []
        seen: set[str] = set()
        for item in posted:
            ask = QuickAsk.from_value({**item, "id": str(item.get("id") or "new")})
            if ask is None:
                continue
            if ask.id not in before or ask.id in seen:
                ask = replace(ask, id=f"my-{secrets.token_hex(4)}")
            seen.add(ask.id)
            old = QuickAsk.from_value(before.get(ask.id))
            name = " ".join(str(ask.name).split())[: self.NAME_CHARS]
            if old is not None and name in (
                str(old.name),
                getattr(old.name, "vi", old.name),
            ):
                name = old.name
            ask = replace(ask, name=name, text=ask.text.strip()[: self.TEXT_CHARS])
            kept.append({**before.get(ask.id, {}), **ask.to_value()})
        kept += [
            raw for raw in self._stored(self.ASKS) if QuickAsk.from_value(raw) is None
        ]
        self._repo.update_section(self.SECTION, {self.ASKS: kept})
        return self.all()

    def add_shipped(
        self, sample: str, asks: Sequence[QuickAsk], note_type_id: str, name: str
    ) -> int:
        """Add the asks ``sample`` ships, on the note type it is installed as; the ones it
        added before are left as the learner has them.

        Args:
            sample: The sample's id (its asks are ``<sample>.<id>``).
            asks: What it ships; a scope names only the card template, if any.
            note_type_id: The installed note type's id, as text.
            name: Its name.

        Returns:
            How many were added.
        """
        shipped = [str(ask_id) for ask_id in self._stored(self.SHIPPED)]
        new = [
            replace(
                ask,
                id=f"{sample}.{ask.id}",
                where=tuple(
                    AskScope(note_type_id, name, scope.card)
                    for scope in ask.where or (AskScope("", name),)
                ),
            )
            for ask in asks
            if f"{sample}.{ask.id}" not in shipped
        ]
        if new:
            self._repo.update_section(
                self.SECTION,
                {
                    self.ASKS: [
                        *self._stored(self.ASKS),
                        *(ask.to_value() for ask in new),
                    ],
                    self.SHIPPED: [*shipped, *(ask.id for ask in new)],
                },
            )
        return len(new)

    def _stored(self, key: str) -> list[Any]:
        try:
            value = self._repo.raw_section(self.SECTION).get(key)
        # Boundary: a config that cannot be read shows no asks; it never stops a review.
        except Exception:
            logger.exception("assistant: cannot read [%s] %s", self.SECTION, key)
            return []
        return list(value) if isinstance(value, list) else []
